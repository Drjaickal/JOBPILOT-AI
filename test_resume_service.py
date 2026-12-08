
import pytest

from jobpilot.database import SessionLocal
from jobpilot.services.candidate_service import create_candidate
from jobpilot.services.job_service import create_job
from jobpilot.services.resume_service import (
    create_resume_version,
    get_resume_by_id,
    get_candidate_resumes,
    get_original_resume,
    get_job_resume_versions,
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
        full_name="Resume Test Candidate",
        email="resume.test@example.com",
    )

    job = create_job(
        db,
        title="AI Engineer Intern",
        company="Example AI",
        source_url="https://example.com/resume-test-job",
    )

    return candidate, job


def test_register_original_resume(db, candidate_and_job):
    candidate, _ = candidate_and_job

    resume = create_resume_version(
        db,
        candidate_id=candidate.id,
        filename="original.pdf",
        file_path="data/resumes/original.pdf",
    )

    assert resume.id is not None
    assert resume.is_original is True
    assert resume.job_id is None


def test_register_tailored_resume(db, candidate_and_job):
    candidate, job = candidate_and_job

    resume = create_resume_version(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
        filename="tailored.pdf",
        file_path="data/resumes/tailored.pdf",
        version_type="tailored",
    )

    assert resume.is_original is False
    assert resume.job_id == job.id


def test_duplicate_original_resume_is_rejected(db, candidate_and_job):
    candidate, _ = candidate_and_job

    create_resume_version(
        db,
        candidate_id=candidate.id,
        filename="original.pdf",
        file_path="data/resumes/original.pdf",
    )

    with pytest.raises(ValueError, match="already registered"):
        create_resume_version(
            db,
            candidate_id=candidate.id,
            filename="second.pdf",
            file_path="data/resumes/second.pdf",
        )


def test_invalid_version_type_is_rejected(db, candidate_and_job):
    candidate, _ = candidate_and_job

    with pytest.raises(ValueError, match="version_type"):
        create_resume_version(
            db,
            candidate_id=candidate.id,
            filename="invalid.pdf",
            file_path="data/resumes/invalid.pdf",
            version_type="backup",
        )


def test_empty_resume_metadata_is_rejected(db, candidate_and_job):
    candidate, _ = candidate_and_job

    with pytest.raises(ValueError, match="cannot be empty"):
        create_resume_version(
            db,
            candidate_id=candidate.id,
            filename=" ",
            file_path="data/resumes/original.pdf",
        )


def test_resume_retrieval_and_history(db, candidate_and_job):
    candidate, job = candidate_and_job

    original = create_resume_version(
        db,
        candidate_id=candidate.id,
        filename="original.pdf",
        file_path="data/resumes/original.pdf",
    )

    tailored = create_resume_version(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
        filename="tailored.pdf",
        file_path="data/resumes/tailored.pdf",
        version_type="tailored",
    )

    assert get_resume_by_id(db, original.id).id == original.id
    assert get_original_resume(db, candidate.id).id == original.id

    assert len(get_candidate_resumes(db, candidate.id)) == 2

    job_resumes = get_job_resume_versions(db, job.id)
    assert len(job_resumes) == 1
    assert job_resumes[0].id == tailored.id
