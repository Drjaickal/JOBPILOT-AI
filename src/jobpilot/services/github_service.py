
import base64
import re

import httpx


class GitHubAPIError(Exception):
    """Raised when GitHub API requests fail."""


class GitHubService:
    BASE_URL = "https://api.github.com"

    def __init__(
        self,
        client: httpx.Client | None = None,
        timeout: float = 20.0,
    ):
        self.client = client or httpx.Client(
            timeout=timeout,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "JOBPILOT-AI",
            },
        )
        self._owns_client = client is None

    def close(self):
        if self._owns_client:
            self.client.close()

    def _request(self, endpoint: str, params=None):
        url = f"{self.BASE_URL}{endpoint}"

        try:
            response = self.client.get(url, params=params)
        except httpx.HTTPError as exc:
            raise GitHubAPIError(
                f"Could not connect to GitHub: {exc}"
            ) from exc

        if response.status_code == 404:
            raise GitHubAPIError(
                "GitHub user or repository was not found."
            )

        if response.status_code == 403:
            remaining = response.headers.get(
                "X-RateLimit-Remaining"
            )
            reset = response.headers.get("X-RateLimit-Reset")

            raise GitHubAPIError(
                "GitHub API access was denied or rate-limited. "
                f"Remaining requests: {remaining}. "
                f"Rate limit reset timestamp: {reset}."
            )

        if response.status_code >= 400:
            raise GitHubAPIError(
                f"GitHub API returned HTTP {response.status_code}: "
                f"{response.text[:500]}"
            )

        try:
            return response.json()
        except ValueError as exc:
            raise GitHubAPIError(
                "GitHub returned invalid JSON."
            ) from exc

    @staticmethod
    def _validate_username(username: str):
        if not isinstance(username, str):
            raise ValueError("GitHub username must be a string.")

        username = username.strip()

        if not re.fullmatch(
            r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?",
            username,
        ):
            raise ValueError("Invalid GitHub username.")

        return username

    def list_repositories(
        self,
        username: str,
        limit: int = 100,
    ) -> list[dict]:
        """Discover public repositories for a GitHub user."""

        username = self._validate_username(username)

        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500.")

        repositories = []
        page = 1

        while len(repositories) < limit:
            per_page = min(100, limit - len(repositories))

            data = self._request(
                f"/users/{username}/repos",
                params={
                    "type": "owner",
                    "sort": "updated",
                    "direction": "desc",
                    "per_page": per_page,
                    "page": page,
                },
            )

            if not isinstance(data, list):
                raise GitHubAPIError(
                    "Unexpected repository response from GitHub."
                )

            if not data:
                break

            for repo in data:
                repositories.append({
                    "github_repo_id": repo["id"],
                    "name": repo["name"],
                    "full_name": repo["full_name"],
                    "description": repo.get("description"),
                    "html_url": repo["html_url"],
                    "homepage": repo.get("homepage"),
                    "primary_language": repo.get("language"),
                    "languages_url": repo.get("languages_url"),
                    "topics": repo.get("topics", []),
                    "stars": repo.get("stargazers_count", 0),
                    "forks": repo.get("forks_count", 0),
                    "is_fork": repo.get("fork", False),
                    "is_private": repo.get("private", False),
                    "default_branch": repo.get("default_branch"),
                    "updated_at": repo.get("updated_at"),
                })

                if len(repositories) >= limit:
                    break

            if len(data) < per_page:
                break

            page += 1

        return repositories

    def get_repository_languages(
        self,
        full_name: str,
    ) -> dict:
        """Retrieve language byte counts for a repository."""

        if not re.fullmatch(
            r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
            full_name,
        ):
            raise ValueError("Invalid repository full name.")

        data = self._request(
            f"/repos/{full_name}/languages"
        )

        if not isinstance(data, dict):
            raise GitHubAPIError(
                "Unexpected language response from GitHub."
            )

        return data

    def get_readme(self, full_name: str) -> str:
        """Download and decode a repository's README."""

        if not re.fullmatch(
            r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
            full_name,
        ):
            raise ValueError("Invalid repository full name.")

        try:
            data = self._request(
                f"/repos/{full_name}/readme"
            )
        except GitHubAPIError as exc:
            if "not found" in str(exc).lower():
                return ""
            raise

        if not isinstance(data, dict):
            raise GitHubAPIError(
                "Unexpected README response from GitHub."
            )

        if data.get("encoding") != "base64":
            raise GitHubAPIError(
                "Unsupported README encoding."
            )

        try:
            content = base64.b64decode(
                data.get("content", ""),
                validate=False,
            )
            return content.decode("utf-8", errors="replace").strip()
        except Exception as exc:
            raise GitHubAPIError(
                "Could not decode repository README."
            ) from exc
