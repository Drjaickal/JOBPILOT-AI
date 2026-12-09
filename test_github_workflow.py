from jobpilot.services.github_workflow import GitHubWorkflow


class FakeGitHub:
    def __init__(self, repos=None):
        self.repos = repos or []
        self.closed = False

    def list_repositories(self, username, limit=100):
        assert username == "sample-user"
        return self.repos[:limit]

    def get_readme(self, full_name):
        return "# Sample"

    def get_repository_languages(self, full_name):
        return {"Python": 1200}

    def close(self):
        self.closed = True


class FakeInspector:
    def __init__(self, inspection):
        self.inspection = inspection
        self.closed = False

    def inspect_repository(self, full_name, branch):
        assert full_name == "sample-user/demo"
        assert branch == "main"
        return self.inspection

    def close(self):
        self.closed = True


class FakeAnalyzer:
    def __init__(self, result=None):
        self.result = result or {"ready_for_human_review": False}

    def analyze_repository(self, repository, inspection, *, readme=""):
        assert repository["full_name"] == "sample-user/demo"
        assert inspection["source_files"]
        assert readme == "# Sample"
        return self.result


def test_discover_delegates_and_respects_limit():
    repos = [{"full_name": "sample-user/demo"}]
    workflow = GitHubWorkflow(
        github_service=FakeGitHub(repos),
        inspector=FakeInspector({}),
        analyzer=FakeAnalyzer(),
    )
    try:
        assert workflow.discover("sample-user", limit=1) == repos
    finally:
        workflow.close()


def test_analyze_combines_inspection_readme_languages_and_model_result():
    repo = {
        "full_name": "sample-user/demo",
        "name": "demo",
        "default_branch": "main",
    }
    inspection = {
        "source_files": [{"path": "main.py", "content": "print('hello')"}],
        "files_downloaded": 1,
    }
    model_result = {"ready_for_human_review": True, "evidence_verified": 3}
    workflow = GitHubWorkflow(
        github_service=FakeGitHub([repo]),
        inspector=FakeInspector(inspection),
        analyzer=FakeAnalyzer(model_result),
    )
    try:
        bundle = workflow.analyze(repo)
        assert bundle["inspection"] == inspection
        assert bundle["readme"] == "# Sample"
        assert bundle["languages"] == {"Python": 1200}
        assert bundle["result"] == model_result
    finally:
        workflow.close()


def test_analyze_rejects_missing_repository_branch():
    workflow = GitHubWorkflow(
        github_service=FakeGitHub(),
        inspector=FakeInspector({}),
        analyzer=FakeAnalyzer(),
    )
    try:
        try:
            workflow.analyze({"full_name": "sample-user/demo"})
        except ValueError as exc:
            assert "default_branch" in str(exc)
        else:
            raise AssertionError("Expected missing branch validation.")
    finally:
        workflow.close()


def test_optional_token_header_is_not_persisted_or_exposed():
    headers = GitHubWorkflow._auth_headers("ghp-example-token")
    assert headers["Authorization"] == "Bearer ghp-example-token"
    assert "Authorization" not in GitHubWorkflow._auth_headers(None)
    assert "Authorization" not in GitHubWorkflow._auth_headers("   ")
