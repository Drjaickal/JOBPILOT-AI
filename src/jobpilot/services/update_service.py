"""Read-only stable-release checker for JOBPILOT AI.

Phase 1 only checks GitHub Releases metadata. It does not download or install
updates. Installation and rollback are deliberately handled in later phases.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import httpx

from jobpilot.version import (
    APP_VERSION,
    GITHUB_OWNER,
    GITHUB_REPOSITORY,
    UPDATE_CHANNEL,
)

_GITHUB_API = "https://api.github.com"
_VERSION_PATTERN = re.compile(r"^v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


class UpdateCheckError(RuntimeError):
    """Raised when the stable release check cannot be completed."""


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    size: int
    download_url: str
    content_type: str


@dataclass(frozen=True)
class UpdateInfo:
    current_version: str
    latest_version: str
    update_available: bool
    release_name: str
    release_url: str
    release_notes: str
    published_at: str
    assets: tuple[ReleaseAsset, ...]
    channel: str = "stable"


def _version_tuple(value: str) -> tuple[int, int, int]:
    """Parse a strict three-part semantic version, optionally prefixed by v."""
    match = _VERSION_PATTERN.fullmatch(value.strip())
    if not match:
        raise UpdateCheckError(
            f"Invalid version '{value}'. Expected a stable version like 1.2.3."
        )
    return tuple(int(part) for part in match.groups())


class UpdateService:
    """Checks the latest non-draft, non-prerelease GitHub release."""

    def __init__(
        self,
        current_version: str = APP_VERSION,
        owner: str = GITHUB_OWNER,
        repository: str = GITHUB_REPOSITORY,
        timeout: float = 12.0,
        client: httpx.Client | None = None,
    ) -> None:
        _version_tuple(current_version)
        self.current_version = current_version.removeprefix("v")
        self.owner = owner
        self.repository = repository
        self.timeout = timeout
        self._client = client

    @property
    def releases_url(self) -> str:
        return f"{_GITHUB_API}/repos/{self.owner}/{self.repository}/releases/latest"

    def check_for_updates(self) -> UpdateInfo:
        """Fetch stable release metadata and compare it with local version."""
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "JOBPILOT-AI-Updater",
        }

        owns_client = self._client is None
        client = self._client or httpx.Client(
            timeout=httpx.Timeout(self.timeout),
            follow_redirects=True,
            headers=headers,
        )
        try:
            response = client.get(self.releases_url, headers=headers)
            if response.status_code == 404:
                raise UpdateCheckError(
                    "No published stable GitHub Release was found for "
                    f"{self.owner}/{self.repository}. Publish a non-draft, "
                    "non-prerelease release before testing update detection."
                )
            if response.status_code == 403:
                raise UpdateCheckError(
                    "GitHub temporarily rate-limited this update check. "
                    "Please try again later."
                )
            response.raise_for_status()
            payload = response.json()
        except UpdateCheckError:
            raise
        except httpx.TimeoutException as exc:
            raise UpdateCheckError(
                "GitHub update check timed out. Check your internet connection."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise UpdateCheckError(
                f"GitHub returned HTTP {exc.response.status_code} "
                "while checking for updates."
            ) from exc
        except httpx.RequestError as exc:
            raise UpdateCheckError(
                "Could not connect to GitHub. Check your internet connection."
            ) from exc
        except ValueError as exc:
            raise UpdateCheckError("GitHub returned invalid release metadata.") from exc
        finally:
            if owns_client:
                client.close()

        if not isinstance(payload, dict):
            raise UpdateCheckError("GitHub returned an unexpected release response.")
        if payload.get("draft") is True or payload.get("prerelease") is True:
            raise UpdateCheckError(
                "The GitHub latest-release endpoint returned a non-stable release."
            )

        tag = payload.get("tag_name")
        release_url = payload.get("html_url")
        if not isinstance(tag, str) or not isinstance(release_url, str):
            raise UpdateCheckError(
                "The GitHub release is missing its version tag or release URL."
            )

        latest_version = tag.removeprefix("v")
        current_tuple = _version_tuple(self.current_version)
        latest_tuple = _version_tuple(latest_version)

        raw_assets = payload.get("assets", [])
        if not isinstance(raw_assets, list):
            raw_assets = []
        assets: list[ReleaseAsset] = []
        for item in raw_assets:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            download_url = item.get("browser_download_url")
            if not isinstance(name, str) or not isinstance(download_url, str):
                continue
            # Only HTTPS GitHub-hosted release assets are accepted as metadata.
            if not download_url.startswith("https://github.com/"):
                continue
            assets.append(
                ReleaseAsset(
                    name=name,
                    size=int(item.get("size") or 0),
                    download_url=download_url,
                    content_type=str(item.get("content_type") or ""),
                )
            )

        return UpdateInfo(
            current_version=self.current_version,
            latest_version=latest_version,
            update_available=latest_tuple > current_tuple,
            release_name=str(payload.get("name") or f"JOBPILOT AI {tag}"),
            release_url=release_url,
            release_notes=str(payload.get("body") or "No release notes provided."),
            published_at=str(payload.get("published_at") or ""),
            assets=tuple(assets),
            channel=UPDATE_CHANNEL,
        )
