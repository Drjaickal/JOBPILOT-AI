import json

import pytest

from jobpilot.services.github_project_analyzer import (
    GitHubProjectAnalyzer,
    GitHubProjectAnalysisError,
)


class FakeOllamaClient:
    def __init__(self, response, extraction_response=None):
        self.response = response
        self.extraction_response = extraction_response or json.dumps(
            {"evidence_ids": ["E3"]}
        )
        self.calls = []
        self.last_prompt = None
        self.last_system_prompt = None
        self.last_timeout = None
        self.last_num_predict = None

    def chat_json(self, prompt, timeout=600, system_prompt=None,
                  num_predict=3200, json_schema=None):
        self.calls.append(prompt)
        self.last_prompt = prompt
        self.last_system_prompt = system_prompt
        self.last_timeout = timeout
        self.last_num_predict = num_predict
        if prompt.startswith("STAGE 1:"):
            return self.extraction_response
        return self.response


def make_analysis(repository="demo/project", evidence_ids=None):
    ids = evidence_ids or ["E3"]
    evidence = [{"evidence_ids": ids}]
    claim = {
        "title": "API application",
        "description": "A Python API application.",
        "evidence": evidence,
    }
    return {
        "repository": repository,
        "project_summary": claim,
        "problem_statement": claim,
        "architecture": claim,
        "components": [],
        "features": [],
        "technology_stack": [],
        "resume_bullets": [],
        "limitations": [],
        "unknowns": [],
    }


def make_response(**kwargs):
    return json.dumps(make_analysis(**kwargs))


@pytest.fixture
def repository():
    return {
        "full_name": "demo/project",
        "name": "project",
        "description": "Demo repository",
        "primary_language": "Python",
        "languages": {"Python": 1000},
        "topics": [],
        "is_fork": False,
        "html_url": "https://github.com/demo/project",
    }


@pytest.fixture
def inspection():
    return {
        "default_branch": "main",
        "source_files": [{
            "path": "apps/api/main.py",
            "content": (
                "from fastapi import FastAPI\n"
                "app = FastAPI()\n"
                "FastAPI creates the application\n"
            ),
            "source_type": "repository_file",
        }],
    }


def run_analysis(repository, inspection, **kwargs):
    fake = kwargs.pop("fake")
    analyzer = GitHubProjectAnalyzer(ollama_client=fake)
    return analyzer.analyze_repository(repository, inspection)


def test_analyzer_hydrates_exact_source_quote_from_python_catalogue(repository, inspection):
    fake = FakeOllamaClient(make_response())
    result = GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)

    assert result["evidence_total"] == 3
    assert result["evidence_verified"] == 3
    assert result["evidence_unverified"] == 0
    assert result["ready_for_human_review"] is True
    assert result["warnings"] == []
    assert result["analysis"].project_summary.evidence[0].quote == (
        "FastAPI creates the application"
    )


def test_model_cannot_fabricate_quote_because_unknown_ids_are_rejected(repository, inspection):
    # E999 is not present in the selected allow-list.
    fake = FakeOllamaClient(make_response(evidence_ids=["E999"]))
    with pytest.raises(GitHubProjectAnalysisError, match="no valid evidence IDs"):
        GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)


def test_stage_one_unknown_id_is_rejected(repository, inspection):
    fake = FakeOllamaClient(
        make_response(),
        extraction_response=json.dumps({"evidence_ids": ["E999"]}),
    )
    with pytest.raises(GitHubProjectAnalysisError, match="no valid evidence IDs"):
        GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)


def test_stage_one_empty_selection_is_rejected(repository, inspection):
    fake = FakeOllamaClient(
        make_response(),
        extraction_response=json.dumps({"evidence_ids": []}),
    )
    with pytest.raises(GitHubProjectAnalysisError, match="no valid evidence IDs"):
        GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)


def test_invalid_stage_one_json_is_rejected(repository, inspection):
    fake = FakeOllamaClient(make_response(), extraction_response="not json")
    with pytest.raises(GitHubProjectAnalysisError, match="Evidence selection stage failed"):
        GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)


def test_invalid_stage_two_json_is_rejected(repository, inspection):
    fake = FakeOllamaClient("not json")
    with pytest.raises(GitHubProjectAnalysisError, match="Analysis generation stage failed"):
        GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)


def test_repository_identity_mismatch_is_flagged(repository, inspection):
    fake = FakeOllamaClient(make_response(repository="someone/else"))
    result = GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)

    assert result["analysis"].repository == "demo/project"
    assert result["model_repository_label"] == "someone/else"
    assert result["ready_for_human_review"] is False
    assert any("Repository identity mismatch" in x for x in result["warnings"])


def test_inspection_repository_mismatch_blocks_inference(repository, inspection):
    inspection["repository"] = "someone/else"
    fake = FakeOllamaClient(make_response())
    with pytest.raises(GitHubProjectAnalysisError, match="before AI analysis"):
        GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)
    assert fake.calls == []


def test_missing_repository_name_is_rejected(inspection):
    fake = FakeOllamaClient("{}")
    with pytest.raises(GitHubProjectAnalysisError, match="full_name"):
        GitHubProjectAnalyzer(fake).analyze_repository({}, inspection)


def test_empty_source_files_are_rejected(repository):
    fake = FakeOllamaClient("{}")
    with pytest.raises(GitHubProjectAnalysisError, match="No usable repository source"):
        GitHubProjectAnalyzer(fake).analyze_repository(repository, {"source_files": []})


def test_source_catalogue_preserves_exact_source_line(inspection):
    _, source_map = GitHubProjectAnalyzer._prepare_source_files(inspection)
    catalogue = GitHubProjectAnalyzer._build_evidence_catalogue(source_map)
    item = next(x for x in catalogue if x["quote"] == "FastAPI creates the application")
    assert item["source_path"] == "apps/api/main.py"
    assert item["line"] == "3"
    assert item["source_kind"] == "source_code"


def test_readme_is_prioritized_and_classified(repository, inspection):
    fake = FakeOllamaClient(make_response())
    result = GitHubProjectAnalyzer(fake).analyze_repository(
        repository, inspection, readme="# Demo README\nThis project is documented here."
    )
    assert result["evidence_total"] == 3
    assert "README.md" in fake.calls[0]
    assert result["ready_for_human_review"] is True


def test_prompt_uses_ids_not_raw_quote_copying(repository, inspection):
    fake = FakeOllamaClient(make_response())
    GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)
    assert len(fake.calls) == 2
    assert "evidence_ids" in fake.calls[0]
    assert "Never generate quotations" in fake.last_system_prompt
    assert "Never return quote, source_path, or source_kind fields" in fake.last_prompt


def test_ollama_configuration_is_preserved(repository, inspection):
    fake = FakeOllamaClient(make_response())
    analyzer = GitHubProjectAnalyzer(fake)
    analyzer.analyze_repository(repository, inspection)
    assert fake.last_timeout == 600
    assert fake.last_num_predict == analyzer.OLLAMA_NUM_PREDICT


def test_analysis_does_not_auto_approve(repository, inspection):
    fake = FakeOllamaClient(make_response())
    result = GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)
    assert "approved" not in result
    assert "database_id" not in result
    assert result["ready_for_human_review"] is True


def test_verification_note_explains_semantic_limit(repository, inspection):
    fake = FakeOllamaClient(make_response())
    result = GitHubProjectAnalyzer(fake).analyze_repository(repository, inspection)
    assert "semantic correctness" in result["verification_note"]
