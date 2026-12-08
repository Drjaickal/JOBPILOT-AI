
from sqlalchemy import select
from sqlalchemy.orm import Session

from jobpilot.database.models import Job


def create_job(
    db: Session,
    *,
    title: str,
    company: str,
    location: str | None = None,
    description: str | None = None,
    source: str | None = None,
    source_url: str | None = None,
    employment_type: str | None = None,
    salary_min: float | None = None,
    salary_max: float | None = None,
    date_posted=None,
) -> Job:
    """Create a job listing after checking for duplicate source URLs."""

    if source_url:
        existing = db.scalar(
            select(Job).where(Job.source_url == source_url)
        )

        if existing:
            raise ValueError(
                f"Job listing already exists: {source_url}"
            )

    if salary_min is not None and salary_max is not None:
        if salary_min > salary_max:
            raise ValueError("salary_min cannot exceed salary_max")

    job = Job(
        title=title,
        company=company,
        location=location,
        description=description,
        source=source,
        source_url=source_url,
        employment_type=employment_type,
        salary_min=salary_min,
        salary_max=salary_max,
        date_posted=date_posted,
    )

    db.add(job)
    db.flush()

    return job


def get_job_by_id(db: Session, job_id: int) -> Job | None:
    """Retrieve a job using its database ID."""
    return db.get(Job, job_id)


def get_job_by_url(db: Session, source_url: str) -> Job | None:
    """Retrieve a job using its source URL."""

    statement = select(Job).where(Job.source_url == source_url)
    return db.scalar(statement)


def search_jobs(
    db: Session,
    *,
    title: str | None = None,
    company: str | None = None,
    location: str | None = None,
    employment_type: str | None = None,
    limit: int = 50,
) -> list[Job]:
    """Search jobs using optional filters."""

    if not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200")

    statement = select(Job)

    if title:
        statement = statement.where(Job.title.ilike(f"%{title}%"))

    if company:
        statement = statement.where(Job.company.ilike(f"%{company}%"))

    if location:
        statement = statement.where(Job.location.ilike(f"%{location}%"))

    if employment_type:
        statement = statement.where(
            Job.employment_type.ilike(f"%{employment_type}%")
        )

    statement = statement.order_by(Job.created_at.desc()).limit(limit)

    return list(db.scalars(statement).all())


def delete_job(db: Session, job_id: int) -> bool:
    """Delete a job only if it has no linked applications."""

    job = get_job_by_id(db, job_id)

    if job is None:
        return False

    if job.applications:
        raise ValueError(
            "Cannot delete a job that has linked applications."
        )

    db.delete(job)
    db.flush()

    return True
