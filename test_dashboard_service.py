
import pytest

from jobpilot.database import SessionLocal
from jobpilot.services.dashboard_service import (
    get_dashboard_statistics,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def test_dashboard_statistics_structure(db):
    stats = get_dashboard_statistics(db)

    expected_keys = {
        "total_jobs",
        "total_applications",
        "pending_approvals",
        "interviews",
        "total_candidates",
    }

    assert set(stats.keys()) == expected_keys
    assert all(
        isinstance(value, int) and value >= 0
        for value in stats.values()
    )
