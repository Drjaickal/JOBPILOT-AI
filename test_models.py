
from sqlalchemy import inspect

from jobpilot.database.base import Base
from jobpilot.database.connection import engine
from jobpilot.database import models


def test_expected_database_tables_exist():
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    expected_tables = {
        "candidate_profiles",
        "jobs",
        "applications",
        "resume_versions",
        "github_projects",
    }

    missing_tables = expected_tables - tables

    assert not missing_tables, (
        f"Database tables missing: {missing_tables}"
    )


def test_github_project_model_is_registered():
    assert "github_projects" in Base.metadata.tables


def test_candidate_github_relationship_exists():
    assert hasattr(models.CandidateProfile, "github_projects")
    assert hasattr(models.GitHubProject, "candidate")
