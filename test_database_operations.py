
from jobpilot.database import SessionLocal
from jobpilot.database.models import (
    CandidateProfile,
    Job,
    Application,
)


def test_candidate_job_application_crud_and_relationships():
    db = SessionLocal()

    try:
        candidate = CandidateProfile(
            full_name="Test Candidate",
            email="test.jobpilot@example.com",
            location="India",
            skills=["Python", "Java", "React", "SQL"],
            education=[
                {
                    "degree": "B.Tech CSE",
                    "graduation_year": 2027,
                }
            ],
            preferences={
                "employment_type": ["Internship", "Full-time"],
                "work_mode": ["Remote", "Hybrid"],
            },
        )

        job = Job(
            title="Software Development Engineer Intern",
            company="Example Technologies",
            location="Remote",
            description="Test job description",
            source="Manual Test",
            source_url="https://example.com/test-jobpilot-job",
        )

        db.add_all([candidate, job])
        db.flush()

        application = Application(
            candidate=candidate,
            job=job,
            status="saved",
            approval_required=True,
        )

        db.add(application)
        db.flush()

        assert candidate.id is not None
        assert job.id is not None
        assert application.id is not None

        assert application.candidate.full_name == "Test Candidate"
        assert application.job.title == (
            "Software Development Engineer Intern"
        )

        assert len(candidate.applications) == 1
        assert candidate.applications[0].job.company == (
            "Example Technologies"
        )

        assert application.status == "saved"
        assert application.approval_required is True

    finally:
        db.rollback()
        db.close()
