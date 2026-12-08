
import json

import pytest

from jobpilot.intelligence.resume_analyzer import (
    ResumeAnalysis,
    ResumeAnalyzer,
    verify_evidence,
)


SAMPLE_RESUME = """
PROFESSIONAL SUMMARY
Python developer with backend development experience.

TECHNICAL SKILLS
Python, Java, PostgreSQL, FastAPI

EDUCATION
B.Tech Computer Science and Engineering

PROJECTS
EnterpriseIQ - Agentic RAG knowledge platform

EXPERIENCE
Python Developer Intern at Example Technologies

ACHIEVEMENTS
Completed 3 major engineering projects.

CERTIFICATIONS
AWS Cloud Practitioner
"""


def make_valid_response():
    return {
        "professional_summary": (
            "Python developer with backend development experience."
        ),
        "summary_evidence": (
            "Python developer with backend development experience."
        ),
        "skills": [
            {
                "value": "Python",
                "evidence": "Python, Java, PostgreSQL, FastAPI",
            },
            {
                "value": "FastAPI",
                "evidence": "Python, Java, PostgreSQL, FastAPI",
            },
        ],
        "education": [
            {
                "value": "B.Tech Computer Science and Engineering",
                "evidence": "B.Tech Computer Science and Engineering",
            }
        ],
        "experience": [
            {
                "value": "Python Developer Intern",
                "evidence": (
                    "Python Developer Intern at Example Technologies"
                ),
            }
        ],
        "projects": [
            {
                "value": "EnterpriseIQ",
                "evidence": (
                    "EnterpriseIQ - Agentic RAG knowledge platform"
                ),
            }
        ],
        "achievements": [
            {
                "value": "Completed 3 engineering projects",
                "evidence": "Completed 3 major engineering projects.",
            }
        ],
        "certifications": [
            {
                "value": "AWS Cloud Practitioner",
                "evidence": "AWS Cloud Practitioner",
            }
        ],
    }


class FakeOllamaClient:
    """Mock Ollama client. No live model inference."""

    def __init__(self, response):
        self.response = response
        self.received_prompts = []

    def chat_json(self, prompt):
        self.received_prompts.append(prompt)
        return self.response


def test_valid_resume_analysis():
    response = json.dumps(make_valid_response())
    client = FakeOllamaClient(response)

    analyzer = ResumeAnalyzer(client=client)
    result = analyzer.analyze(SAMPLE_RESUME)

    assert result["professional_summary"] == (
        "Python developer with backend development experience."
    )

    assert len(result["skills"]) == 2
    assert len(result["education"]) == 1
    assert len(result["experience"]) == 1
    assert len(result["projects"]) == 1
    assert len(result["achievements"]) == 1
    assert len(result["certifications"]) == 1

    assert result["verification"]["all_facts_verified"] is True
    assert result["verification"]["unverified_facts"] == 0


def test_all_evidence_is_verified():
    analysis = ResumeAnalysis.model_validate(
        make_valid_response()
    )

    result = verify_evidence(analysis, SAMPLE_RESUME)

    assert result["verification"]["verified_facts"] == 7
    assert result["verification"]["unverified_facts"] == 0
    assert result["verification"]["all_facts_verified"] is True
    assert result["summary_verified"] is True

    for category in (
        "skills",
        "education",
        "experience",
        "projects",
        "achievements",
        "certifications",
    ):
        for fact in result[category]:
            assert fact["verified"] is True


def test_unsupported_evidence_is_marked_unverified():
    response_data = make_valid_response()

    response_data["skills"][0]["evidence"] = (
        "Kubernetes, Docker and AWS"
    )

    client = FakeOllamaClient(json.dumps(response_data))
    analyzer = ResumeAnalyzer(client=client)

    result = analyzer.analyze(SAMPLE_RESUME)

    assert result["skills"][0]["verified"] is False
    assert result["skills"][1]["verified"] is True

    assert result["verification"]["unverified_facts"] == 1
    assert result["verification"]["all_facts_verified"] is False


def test_missing_summary_evidence_is_not_verified():
    response_data = make_valid_response()
    response_data["summary_evidence"] = ""

    client = FakeOllamaClient(json.dumps(response_data))
    analyzer = ResumeAnalyzer(client=client)

    result = analyzer.analyze(SAMPLE_RESUME)

    assert result["summary_verified"] is False


def test_empty_resume_is_rejected():
    client = FakeOllamaClient("{}")
    analyzer = ResumeAnalyzer(client=client)

    with pytest.raises(ValueError, match="cannot be empty"):
        analyzer.analyze("")

    with pytest.raises(ValueError, match="cannot be empty"):
        analyzer.analyze("   ")

    assert client.received_prompts == []


def test_empty_ollama_response_is_rejected():
    client = FakeOllamaClient("")
    analyzer = ResumeAnalyzer(client=client)

    with pytest.raises(
        ValueError,
        match="empty resume-analysis response",
    ):
        analyzer.analyze(SAMPLE_RESUME)


def test_invalid_json_response_is_rejected():
    client = FakeOllamaClient(
        "This is not valid JSON"
    )

    analyzer = ResumeAnalyzer(client=client)

    with pytest.raises(
        ValueError,
        match="invalid resume-analysis JSON",
    ):
        analyzer.analyze(SAMPLE_RESUME)



def test_missing_optional_schema_fields_use_defaults():
    incomplete_response = {
        "professional_summary": "Python developer",
        "summary_evidence": "Python developer",
        "skills": [],
    }

    client = FakeOllamaClient(
        json.dumps(incomplete_response)
    )

    analyzer = ResumeAnalyzer(client=client)

    result = analyzer.analyze(SAMPLE_RESUME)

    assert result["professional_summary"] == "Python developer"
    assert result["skills"] == []
    assert result["education"] == []
    assert result["experience"] == []
    assert result["projects"] == []
    assert result["achievements"] == []
    assert result["certifications"] == []



def test_unexpected_schema_fields_are_rejected():
    response_data = make_valid_response()
    response_data["fake_experience"] = (
        "Invented professional experience"
    )

    client = FakeOllamaClient(json.dumps(response_data))
    analyzer = ResumeAnalyzer(client=client)

    with pytest.raises(
        ValueError,
        match="invalid resume-analysis JSON",
    ):
        analyzer.analyze(SAMPLE_RESUME)



def test_prompt_contains_resume_and_factuality_rules():
    client = FakeOllamaClient(
        json.dumps(make_valid_response())
    )

    analyzer = ResumeAnalyzer(client=client)
    analyzer.analyze(SAMPLE_RESUME)

    assert len(client.received_prompts) == 1

    prompt = client.received_prompts[0]

    assert SAMPLE_RESUME in prompt
    assert "Do not invent skills" in prompt
    assert "supporting quotation copied from the resume" in prompt
    assert "Do not create evidence quotations" in prompt



def test_case_and_whitespace_normalization():
    analysis = ResumeAnalysis.model_validate(
        make_valid_response()
    )

    original_text = (
        "PYTHON DEVELOPER   WITH BACKEND\n"
        "DEVELOPMENT EXPERIENCE."
    )

    result = verify_evidence(
        analysis,
        original_text,
    )

    assert result["summary_verified"] is True


def test_analyzer_uses_injected_client():
    response = json.dumps(make_valid_response())
    client = FakeOllamaClient(response)

    analyzer = ResumeAnalyzer(client=client)

    assert analyzer.client is client
