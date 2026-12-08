
import pytest

from jobpilot.database import SessionLocal
from jobpilot.services.candidate_service import (
    create_candidate,
    get_candidate_by_id,
    get_candidate_by_email,
    update_candidate,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def test_create_and_retrieve_candidate(db):
    candidate = create_candidate(
        db,
        full_name="Test Candidate",
        email="candidate.test@example.com",
        location="India",
        skills=["Python", "Java"],
    )

    assert candidate.id is not None
    assert get_candidate_by_id(db, candidate.id).full_name == "Test Candidate"
    assert get_candidate_by_email(
        db, "candidate.test@example.com"
    ).id == candidate.id


def test_update_candidate(db):
    candidate = create_candidate(
        db,
        full_name="Test Candidate",
        email="update.test@example.com",
    )

    updated = update_candidate(
        db,
        candidate.id,
        location="Durgapur, India",
        skills=["Python", "PostgreSQL"],
    )

    assert updated is not None
    assert updated.location == "Durgapur, India"
    assert "PostgreSQL" in updated.skills


def test_update_rejects_unsupported_fields(db):
    candidate = create_candidate(
        db,
        full_name="Test Candidate",
    )

    with pytest.raises(ValueError, match="Unsupported candidate fields"):
        update_candidate(db, candidate.id, unknown_field="invalid")


def test_get_missing_candidate_returns_none(db):
    assert get_candidate_by_id(db, 99999999) is None
