
import base64

import httpx
import pytest

from jobpilot.services.github_service import (
    GitHubAPIError,
    GitHubService,
)


def make_client(handler):
    return httpx.Client(
        transport=httpx.MockTransport(handler)
    )


def test_list_repositories():
    def handler(request):
        assert request.url.path == "/users/Drjaickal/repos"

        return httpx.Response(
            200,
            json=[
                {
                    "id": 123,
                    "name": "JOBPILOT-AI",
                    "full_name": "Drjaickal/JOBPILOT-AI",
                    "description": "Local AI career assistant",
                    "html_url": "https://github.com/Drjaickal/JOBPILOT-AI",
                    "language": "Python",
                    "topics": ["python", "ai"],
                    "stargazers_count": 5,
                    "forks_count": 1,
                    "fork": False,
                    "private": False,
                    "default_branch": "main",
                }
            ],
        )

    client = make_client(handler)
    service = GitHubService(client=client)

    repositories = service.list_repositories("Drjaickal")

    assert len(repositories) == 1
    assert repositories[0]["name"] == "JOBPILOT-AI"
    assert repositories[0]["primary_language"] == "Python"
    assert repositories[0]["github_repo_id"] == 123

    client.close()


def test_get_readme():
    original = "# JOBPILOT AI\nLocal-first career assistant."

    encoded = base64.b64encode(
        original.encode("utf-8")
    ).decode("ascii")

    def handler(request):
        assert request.url.path == (
            "/repos/Drjaickal/JOBPILOT-AI/readme"
        )

        return httpx.Response(
            200,
            json={
                "encoding": "base64",
                "content": encoded,
            },
        )

    client = make_client(handler)
    service = GitHubService(client=client)

    readme = service.get_readme(
        "Drjaickal/JOBPILOT-AI"
    )

    assert readme == original

    client.close()


def test_invalid_username():
    client = make_client(
        lambda request: httpx.Response(200, json=[])
    )
    service = GitHubService(client=client)

    with pytest.raises(ValueError):
        service.list_repositories("invalid username")

    client.close()


def test_github_not_found():
    def handler(request):
        return httpx.Response(404, json={"message": "Not Found"})

    client = make_client(handler)
    service = GitHubService(client=client)

    with pytest.raises(GitHubAPIError):
        service.list_repositories("unknown-user")

    client.close()


def test_repository_limit_validation():
    client = make_client(
        lambda request: httpx.Response(200, json=[])
    )
    service = GitHubService(client=client)

    with pytest.raises(ValueError):
        service.list_repositories("Drjaickal", limit=0)

    client.close()
