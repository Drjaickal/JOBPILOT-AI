
from jobpilot.services.github_source_inspector import (
    GitHubSourceInspector,
)


def test_postgres_password_redaction():
    content = "POSTGRES_PASSWORD: enterpriseiq_dev_password"
    result = GitHubSourceInspector.redact_secrets(content)

    assert "enterpriseiq_dev_password" not in result
    assert "[REDACTED]" in result


def test_api_key_redaction():
    content = 'GEMINI_API_KEY="my-secret-api-key"'
    result = GitHubSourceInspector.redact_secrets(content)

    assert "my-secret-api-key" not in result


def test_bearer_token_redaction():
    content = "Authorization: Bearer abc123secret"
    result = GitHubSourceInspector.redact_secrets(content)

    assert "abc123secret" not in result


def test_private_key_redaction():
    content = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "private-secret-content\n"
        "-----END RSA PRIVATE KEY-----"
    )
    result = GitHubSourceInspector.redact_secrets(content)

    assert "private-secret-content" not in result
    assert "[REDACTED PRIVATE KEY]" in result
