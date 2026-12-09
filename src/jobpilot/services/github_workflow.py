from __future__ import annotations

import os
from typing import Any

import httpx

from jobpilot.services.github_service import GitHubService
from jobpilot.services.github_source_inspector import GitHubSourceInspector
from jobpilot.services.github_project_analyzer import GitHubProjectAnalyzer


class GitHubWorkflow:
    """Orchestrates discovery and evidence-grounded local analysis.

    No database writes or approvals happen in this class.
    """

    def __init__(
        self,
        *,
        github_service: Any | None = None,
        inspector: Any | None = None,
        analyzer: Any | None = None,
        api_client: httpx.Client | None = None,
        raw_client: httpx.Client | None = None,
    ):
        self._owns_api_client = api_client is None
        self._owns_raw_client = raw_client is None
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "JOBPILOT-AI",
        }
        token = os.getenv("GITHUB_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"

        self.api_client = api_client or httpx.Client(
            headers=headers, timeout=20.0, follow_redirects=True
        )
        self.raw_client = raw_client or httpx.Client(
            headers={"User-Agent": "JOBPILOT-AI"},
            timeout=20.0,
            follow_redirects=True,
        )
        self.github = github_service or GitHubService(client=self.api_client)
        self.inspector = inspector or GitHubSourceInspector(
            api_client=self.api_client,
            raw_client=self.raw_client,
        )
        self.analyzer = analyzer or GitHubProjectAnalyzer()

    @staticmethod
    def _auth_headers(token: str | None) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "JOBPILOT-AI",
        }
        if token and token.strip():
            headers["Authorization"] = f"Bearer {token.strip()}"
        return headers

    @classmethod
    def with_token(cls, token: str | None = None, **kwargs):
        """Create a workflow with an optional token without persisting it."""
        headers = cls._auth_headers(token)
        api_client = kwargs.pop("api_client", None) or httpx.Client(
            headers=headers, timeout=20.0, follow_redirects=True
        )
        raw_client = kwargs.pop("raw_client", None) or httpx.Client(
            headers={"User-Agent": "JOBPILOT-AI"},
            timeout=20.0,
            follow_redirects=True,
        )
        instance = cls(api_client=api_client, raw_client=raw_client, **kwargs)
        instance._owns_api_client = True
        instance._owns_raw_client = True
        return instance

    def discover(self, username: str, limit: int = 100) -> list[dict]:
        return self.github.list_repositories(username, limit=limit)

    def analyze(self, repository: dict) -> dict:
        full_name = repository.get("full_name")
        branch = repository.get("default_branch")
        if not full_name or not branch:
            raise ValueError("Repository metadata is missing full_name or default_branch.")

        inspection = self.inspector.inspect_repository(full_name, branch)
        readme = self.github.get_readme(full_name)
        try:
            languages = self.github.get_repository_languages(full_name)
        except Exception:
            # Language metadata is helpful but not required for source analysis.
            languages = {}

        metadata = dict(repository)
        metadata["languages"] = languages
        result = self.analyzer.analyze_repository(
            metadata,
            inspection,
            readme=readme,
        )
        return {
            "repository": metadata,
            "inspection": inspection,
            "readme": readme,
            "languages": languages,
            "result": result,
        }

    def close(self):
        # Services do not close injected clients; this workflow owns the clients.
        self.inspector.close()
        self.github.close()
        if self._owns_api_client:
            self.api_client.close()
        if self._owns_raw_client:
            self.raw_client.close()
