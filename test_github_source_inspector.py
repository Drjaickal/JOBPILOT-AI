import httpx
import pytest

from jobpilot.services.github_source_inspector import (
    GitHubInspectionError,
    GitHubSourceInspector,
)


def make_inspector(api_handler=None, raw_handler=None, **kwargs):
    api_transport = httpx.MockTransport(
        api_handler or (lambda request: httpx.Response(
            200, json={"tree": []}
        ))
    )
    raw_transport = httpx.MockTransport(
        raw_handler or (lambda request: httpx.Response(404))
    )
    api_client = httpx.Client(transport=api_transport)
    raw_client = httpx.Client(transport=raw_transport)
    return GitHubSourceInspector(
        api_client=api_client,
        raw_client=raw_client,
        **kwargs,
    ), api_client, raw_client


@pytest.mark.parametrize(
    "branch",
    ["main", "develop", "feature/new-api", "release/2026.12"],
)
def test_valid_branch_names_are_accepted(branch):
    assert GitHubSourceInspector._validate_branch(branch) == branch


@pytest.mark.parametrize(
    "branch",
    ["", "../main", "/main", "main/", "feature//x", "bad name",
     "branch..name", "branch.lock", "x@{y}", "bad?branch"],
)
def test_invalid_branch_names_are_rejected(branch):
    with pytest.raises(ValueError):
        GitHubSourceInspector._validate_branch(branch)


def test_json_api_key_is_redacted():
    source = '{"GEMINI_API_KEY": "secret-value", "mode": "local"}'
    result = GitHubSourceInspector.redact_secrets(source)
    assert "secret-value" not in result
    assert '"mode": "local"' in result


def test_json_password_is_redacted():
    source = '{"password":"p@ssword123","host":"localhost"}'
    result = GitHubSourceInspector.redact_secrets(source)
    assert "p@ssword123" not in result
    assert '"host":"localhost"' in result


def test_database_url_credentials_are_redacted():
    source = "DATABASE_URL=postgresql://user:secret@localhost:5432/app"
    result = GitHubSourceInspector.redact_secrets(source)
    assert "secret" not in result
    assert "user:secret" not in result
    assert "[REDACTED]" in result


def test_bearer_token_is_redacted():
    result = GitHubSourceInspector.redact_secrets(
        "Authorization: Bearer abc123secret"
    )
    assert "abc123secret" not in result


def test_private_key_block_is_redacted():
    source = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "private-secret-content\n"
        "-----END RSA PRIVATE KEY-----"
    )
    result = GitHubSourceInspector.redact_secrets(source)
    assert "private-secret-content" not in result
    assert "[REDACTED PRIVATE KEY]" in result


def test_non_secret_configuration_is_preserved():
    source = 'APP_ENV="development"\nPORT=8000\n'
    assert GitHubSourceInspector.redact_secrets(source) == source


def test_inspection_reports_truncated_file_metadata():
    def api_handler(request):
        return httpx.Response(200, json={
            "truncated": False,
            "tree": [{"path": "src/main.py", "type": "blob"}],
        })

    def raw_handler(request):
        return httpx.Response(
            200,
            content=b"0123456789",
            headers={"content-type": "text/plain", "content-length": "10"},
        )

    inspector, api_client, raw_client = make_inspector(
        api_handler, raw_handler, max_file_bytes=5, max_total_bytes=20
    )
    try:
        result = inspector.inspect_repository("owner/repo", "main")
    finally:
        inspector.close()
        api_client.close()
        raw_client.close()

    item = result["source_files"][0]
    assert item["content"] == "01234"
    assert item["truncated"] is True
    assert item["original_size_bytes"] == 10
    assert item["downloaded_size_bytes"] == 5


def test_inspection_accepts_slash_branch():
    requested = {}

    def api_handler(request):
        requested["url"] = str(request.url)
        return httpx.Response(200, json={"tree": []})

    inspector, api_client, raw_client = make_inspector(api_handler)
    try:
        result = inspector.inspect_repository("owner/repo", "feature/new-api")
    finally:
        inspector.close()
        api_client.close()
        raw_client.close()

    assert result["default_branch"] == "feature/new-api"
    assert "feature%2Fnew-api" in requested["url"]


def test_invalid_tree_shape_is_rejected():
    inspector, api_client, raw_client = make_inspector(
        lambda request: httpx.Response(200, json={"tree": "not-a-list"})
    )
    try:
        with pytest.raises(GitHubInspectionError, match="invalid repository tree"):
            inspector.inspect_repository("owner/repo", "main")
    finally:
        inspector.close()
        api_client.close()
        raw_client.close()


def test_api_non_object_json_is_rejected():
    inspector, api_client, raw_client = make_inspector(
        lambda request: httpx.Response(200, json=["unexpected"])
    )
    try:
        with pytest.raises(GitHubInspectionError, match="unexpected response"):
            inspector.inspect_repository("owner/repo", "main")
    finally:
        inspector.close()
        api_client.close()
        raw_client.close()


def test_file_selection_skips_environment_files():
    inspector, api_client, raw_client = make_inspector()
    try:
        assert inspector._is_candidate_file("src/main.py")
        assert not inspector._is_candidate_file(".env")
        assert not inspector._is_candidate_file("config/.env.production")
        assert not inspector._is_candidate_file("keys/private.pem")
    finally:
        inspector.close()
        api_client.close()
        raw_client.close()
