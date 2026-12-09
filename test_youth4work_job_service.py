import httpx
import pytest

from jobpilot.services.youth4work_job_service import (
    Youth4workJobService, Youth4workError
)


class FakeResponse:
    status_code = 200
    def raise_for_status(self):
        return None
    def json(self):
        return {
            "hasMore": True,
            "browseAll": "https://www.cos.youth4work.com/jobs",
            "results": [{
                "id": 123,
                "title": "Python Developer Intern",
                "company": "Example",
                "city": "Gurgaon",
                "type": "internship",
                "experienceYears": "0 - 1",
                "skills": "Python, SQL",
                "posted": "2026-12-08",
                "url": "https://www.cos.youth4work.com/jobs/123",
                "salaryLakhsPerYear": "2-3",
            }]
        }


class FakeClient:
    def __init__(self, response=None):
        self.response = response or FakeResponse()
        self.call = None
    def post(self, url, json):
        self.call = (url, json)
        return self.response


def test_search_normalizes_live_job_and_query():
    client = FakeClient()
    result = Youth4workJobService(client=client).search_jobs(
        query="python", city="Gurgaon", job_type="internship"
    )
    assert result["jobs"][0]["title"] == "Python Developer Intern"
    assert result["jobs"][0]["url"].startswith("https://")
    assert result["has_more"] is True
    assert client.call[1] == {
        "page": 1, "query": "python", "city": "Gurgaon", "type": "internship"
    }


def test_invalid_page_is_rejected():
    with pytest.raises(ValueError):
        Youth4workJobService(client=FakeClient()).search_jobs(page=51)


def test_invalid_job_type_is_rejected():
    with pytest.raises(ValueError):
        Youth4workJobService(client=FakeClient()).search_jobs(job_type="contract")


def test_malformed_provider_result_is_skipped():
    payload = {"results": [{"title": "No URL", "company": "Example"}]}
    class BadResponse(FakeResponse):
        def json(self):
            return payload
    result = Youth4workJobService(client=FakeClient(BadResponse())).search_jobs()
    assert result["jobs"] == []


def test_rate_limit_is_reported():
    class LimitedResponse(FakeResponse):
        status_code = 429
        def raise_for_status(self):
            request = httpx.Request("POST", "https://example.test")
            response = httpx.Response(429, request=request)
            raise httpx.HTTPStatusError("limited", request=request, response=response)
    with pytest.raises(Youth4workError, match="rate limit"):
        Youth4workJobService(client=FakeClient(LimitedResponse())).search_jobs()
