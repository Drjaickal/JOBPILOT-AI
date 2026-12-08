
from sqlalchemy import select
from sqlalchemy.orm import Session

from jobpilot.database.models import ResumeVersion


def create_resume_version(
    db: Session,
    *,
    candidate_id: int,
    filename: str,
    file_path: str,
    version_type: str = "original",
    job_id: int | None = None,
) -> ResumeVersion:
    """
    Store resume metadata.

    This service does not modify, overwrite, or generate resume files.
    """

    allowed_types = {"original", "tailored"}

    if version_type not in allowed_types:
        raise ValueError(
            f"version_type must be one of: {sorted(allowed_types)}"
        )

    if not filename.strip() or not file_path.strip():
        raise ValueError("Filename and file path cannot be empty.")

    if version_type == "original":
        existing_original = db.scalar(
            select(ResumeVersion).where(
                ResumeVersion.candidate_id == candidate_id,
                ResumeVersion.is_original.is_(True),
            )
        )

        if existing_original:
            raise ValueError(
                "An original resume is already registered for this candidate."
            )

    resume = ResumeVersion(
        candidate_id=candidate_id,
        job_id=job_id,
        filename=filename,
        file_path=file_path,
        version_type=version_type,
        is_original=(version_type == "original"),
    )

    db.add(resume)
    db.flush()

    return resume


def get_resume_by_id(
    db: Session,
    resume_id: int,
) -> ResumeVersion | None:
    return db.get(ResumeVersion, resume_id)


def get_candidate_resumes(
    db: Session,
    candidate_id: int,
) -> list[ResumeVersion]:
    statement = (
        select(ResumeVersion)
        .where(ResumeVersion.candidate_id == candidate_id)
        .order_by(ResumeVersion.created_at.desc())
    )

    return list(db.scalars(statement).all())


def get_original_resume(
    db: Session,
    candidate_id: int,
) -> ResumeVersion | None:
    statement = select(ResumeVersion).where(
        ResumeVersion.candidate_id == candidate_id,
        ResumeVersion.is_original.is_(True),
    )

    return db.scalar(statement)


def get_job_resume_versions(
    db: Session,
    job_id: int,
) -> list[ResumeVersion]:
    statement = (
        select(ResumeVersion)
        .where(ResumeVersion.job_id == job_id)
        .order_by(ResumeVersion.created_at.desc())
    )

    return list(db.scalars(statement).all())
