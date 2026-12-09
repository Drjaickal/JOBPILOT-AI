
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from jobpilot.database.base import Base
from jobpilot.database import models  # Ensure all models are registered
from jobpilot.services.job_service import (
    create_job,
    get_job_by_id,
    get_job_by_url,
    search_jobs,
    delete_job,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.rollback()
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_create_and_retrieve_job(db):
    job = create_job(
        db,
        title="Python Developer Intern",
        company="Example AI",
        location="Remote",
        source_url="https://example.com/test-python-job",
        employment_type="Internship",
    )

    assert job.id is not None
    assert get_job_by_id(db, job.id).company == "Example AI"
    assert get_job_by_url(
        db, "https://example.com/test-python-job"
    ).id == job.id


def test_search_jobs_by_filters(db):
    create_job(
        db,
        title="Python Developer Intern",
        company="Example AI",
        location="Remote",
        source_url="https://example.com/search-python",
    )

    create_job(
        db,
        title="Junior Software Engineer",
        company="Example Tech",
        location="Bangalore",
        source_url="https://example.com/search-sde",
    )

    results = search_jobs(db, title="Python")
    assert len(results) == 1
    assert results[0].company == "Example AI"

    results = search_jobs(db, location="Bangalore")
    assert len(results) == 1
    assert results[0].company == "Example Tech"


def test_duplicate_job_url_is_rejected(db):
    url = "https://example.com/duplicate-job"

    create_job(
        db,
        title="Python Developer",
        company="Example AI",
        source_url=url,
    )

    with pytest.raises(ValueError, match="already exists"):
        create_job(
            db,
            title="Duplicate",
            company="Another Company",
            source_url=url,
        )


def test_invalid_salary_range_is_rejected(db):
    with pytest.raises(ValueError, match="salary_min"):
        create_job(
            db,
            title="Developer",
            company="Example",
            salary_min=30000,
            salary_max=20000,
        )


def test_search_limit_validation(db):
    with pytest.raises(ValueError, match="limit"):
        search_jobs(db, limit=0)


def test_delete_unlinked_job(db):
    job = create_job(
        db,
        title="Temporary Job",
        company="Example",
        source_url="https://example.com/delete-job",
    )

    assert delete_job(db, job.id) is True
    assert get_job_by_id(db, job.id) is None


def test_missing_job_delete_returns_false(db):
    assert delete_job(db, 99999999) is False
