"""Isolated tests for the job/application workflow services used by the UI."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from jobpilot.database.base import Base
from jobpilot.database import models  # noqa: F401 - register ORM models
from jobpilot.services.job_service import create_job, search_jobs
from jobpilot.services.application_service import (
    create_application,
    request_approval,
    approve_application,
    mark_application_applied,
)
from jobpilot.services.candidate_service import create_candidate


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )
    session = testing_session()

    try:
        yield session
    finally:
        session.rollback()
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_job_can_be_created_and_found(db):
    job = create_job(
        db,
        title="QA Test Role",
        company="Example QA Company",
        location="Remote",
        employment_type="Internship",
    )
    assert job.id is not None
    results = search_jobs(db, title="QA Test Role")
    assert any(item.id == job.id for item in results)


def test_job_duplicate_source_url_is_rejected(db):
    url = "https://example.test/jobs/duplicate-check"
    create_job(db, title="Developer Intern", company="Example", source_url=url)
    with pytest.raises(ValueError, match="already exists"):
        create_job(db, title="Developer Intern", company="Example", source_url=url)


def test_saved_job_application_requires_explicit_approval(db):
    candidate = create_candidate(db, full_name="Workflow Test Candidate")
    job = create_job(db, title="Backend Intern", company="Example")
    application = create_application(
        db, candidate_id=candidate.id, job_id=job.id
    )
    assert application.status == "saved"

    request_approval(db, application.id)
    approve_application(db, application.id)
    mark_application_applied(db, application.id)

    assert application.status == "applied"
    assert application.approved_at is not None
    assert application.applied_at is not None
