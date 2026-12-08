
import pytest

from jobpilot.database import SessionLocal
from jobpilot.services.candidate_service import create_candidate
from jobpilot.services.job_service import create_job
from jobpilot.services.application_service import (
    create_application,
    get_application,
    get_candidate_applications,
    request_approval,
    approve_application,
    mark_application_applied,
    mark_application_interview,
    mark_application_rejected,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def candidate_and_job(db):
    candidate = create_candidate(
        db,
        full_name="Test Candidate",
        email="application.test@example.com",
    )

    job = create_job(
        db,
        title="AI Engineer Intern",
        company="Example AI",
        source_url="https://example.com/application-test",
    )

    return candidate, job


def test_application_creation_and_duplicate_protection(
    db, candidate_and_job
):
    candidate, job = candidate_and_job

    application = create_application(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
    )

    assert application.status == "saved"
    assert application.approval_required is True

    with pytest.raises(ValueError, match="already exists"):
        create_application(
            db,
            candidate_id=candidate.id,
            job_id=job.id,
        )


def test_application_requires_approval_before_submission(
    db, candidate_and_job
):
    candidate, job = candidate_and_job

    application = create_application(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
    )

    with pytest.raises(ValueError, match="approval"):
        mark_application_applied(db, application.id)

    request_approval(db, application.id)
    assert application.status == "pending_approval"

    approve_application(db, application.id)
    assert application.status == "approved"
    assert application.approved_at is not None

    mark_application_applied(db, application.id)
    assert application.status == "applied"
    assert application.applied_at is not None


def test_application_interview_transition(db, candidate_and_job):
    candidate, job = candidate_and_job

    application = create_application(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
    )

    request_approval(db, application.id)
    approve_application(db, application.id)
    mark_application_applied(db, application.id)
    mark_application_interview(db, application.id)

    assert application.status == "interview"


def test_application_rejection_transition(db, candidate_and_job):
    candidate, job = candidate_and_job

    application = create_application(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
    )

    request_approval(db, application.id)
    mark_application_rejected(db, application.id)

    assert application.status == "rejected"


def test_application_retrieval(db, candidate_and_job):
    candidate, job = candidate_and_job

    application = create_application(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
    )

    assert get_application(db, application.id).id == application.id

    applications = get_candidate_applications(db, candidate.id)
    assert len(applications) == 1


def test_application_cannot_be_approved_before_request(
    db, candidate_and_job
):
    candidate, job = candidate_and_job

    application = create_application(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
    )

    with pytest.raises(ValueError, match="not awaiting approval"):
        approve_application(db, application.id)
