
from sqlalchemy import inspect

from jobpilot.database.connection import engine
from jobpilot.database.init_db import initialize_database


def test_automatic_database_initialization():
    initialize_database()

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    expected_tables = {
        "candidate_profiles",
        "jobs",
        "applications",
        "resume_versions",
        "github_projects",
    }

    missing = expected_tables - tables

    assert not missing, f"Missing database tables: {missing}"
