"""Read-only public Youth4work job search adapter.

Only public job search is used. It does not sign in, apply, save user data
to Youth4work, or access recruiter contact details.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

import httpx


class Youth4workError(RuntimeError):
    """Raised when the public job search provider cannot be queried."""


class Youth4workJobService:
    SEARCH_URL = "https://mcp.youth4work.com/api/v1/public/tools/search_jobs"
    SOURCE_NAME = "Youth4work"

    def __init__(self, *, timeout: float = 20.0, client: httpx.Client | None = None):
        self.timeout = timeout
        self.client = client

    @staticmethod
    def _normalize_results(payload: Any) -> tuple[list[dict], bool, str | None]:
        # The public endpoint documents a direct JSON object. Be defensive
        # about MCP-style wrappers without accepting arbitrary non-dict data.
        if not isinstance(payload, dict):
            raise Youth4workError("The job provider returned an unexpected response.")
        if isinstance(payload.get("structuredContent"), dict):
            payload = payload["structuredContent"]
        elif isinstance(payload.get("result"), dict):
            payload = payload["result"]

        results = payload.get("results", [])
        if not isinstance(results, list):
            raise Youth4workError("The job provider response has no valid results list.")

        clean = []
        for item in results:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            company = str(item.get("company") or "").strip()
            url = str(item.get("url") or "").strip()
            if not title or not company or not url.startswith(("https://", "http://")):
                continue
            clean.append({
                "provider_id": item.get("id"),
                "title": title[:255],
                "company": company[:255],
                "location": str(item.get("city") or "").strip()[:255] or None,
                "employment_type": str(item.get("type") or "").strip()[:100] or None,
                "experience": str(item.get("experienceYears") or "").strip() or None,
                "skills": str(item.get("skills") or "").strip() or None,
                "posted": str(item.get("posted") or "").strip() or None,
                "url": url[:1000],
                "salary_lakhs_per_year": str(item.get("salaryLakhsPerYear") or "").strip() or None,
                "summary": str(item.get("summary") or "").strip() or None,
            })
        return clean, bool(payload.get("hasMore", False)), payload.get("browseAll")

    def search_jobs(
        self, *, query: str = "", city: str = "", job_type: str = "", page: int = 1
    ) -> dict:
        if not 1 <= page <= 50:
            raise ValueError("page must be between 1 and 50")
        body: dict[str, Any] = {"page": page}
        if query.strip():
            body["query"] = query.strip()[:100]
        if city.strip():
            body["city"] = city.strip()[:100]
        if job_type:
            allowed = {"full-time", "part-time", "internship", "work-from-home"}
            if job_type not in allowed:
                raise ValueError(f"Unsupported Youth4work job type: {job_type}")
            body["type"] = job_type

        owns_client = self.client is None
        client = self.client or httpx.Client(
            timeout=httpx.Timeout(self.timeout),
            headers={"Accept": "application/json", "User-Agent": "JOBPILOT-AI/0.2"},
        )
        try:
            response = client.post(self.SEARCH_URL, json=body)
            if response.status_code == 429:
                raise Youth4workError("Youth4work rate limit reached. Wait before retrying.")
            response.raise_for_status()
            try:
                payload = response.json()
            except ValueError as exc:
                raise Youth4workError("The job provider returned invalid JSON.") from exc
            jobs, has_more, browse_all = self._normalize_results(payload)
            return {
                "jobs": jobs,
                "page": page,
                "has_more": has_more,
                "browse_all": browse_all,
                "source": self.SOURCE_NAME,
                "query": body,
            }
        except httpx.TimeoutException as exc:
            raise Youth4workError("Job search timed out. Please try again.") from exc
        except httpx.HTTPStatusError as exc:
            raise Youth4workError(
                f"Job provider returned HTTP {exc.response.status_code}."
            ) from exc
        except httpx.HTTPError as exc:
            raise Youth4workError(f"Could not connect to Youth4work: {exc}") from exc
        finally:
            if owns_client:
                client.close()


def posted_date(value: str | None):
    """Convert provider YYYY-MM-DD dates to datetime; ignore unknown formats."""
    if not value:
        return None
    try:
        return datetime.combine(date.fromisoformat(value), datetime.min.time())
    except ValueError:
        return None
