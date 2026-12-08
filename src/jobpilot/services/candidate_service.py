
from sqlalchemy import select
from sqlalchemy.orm import Session

from jobpilot.database.models import CandidateProfile


def create_candidate(
    db: Session,
    *,
    full_name: str,
    email: str | None = None,
    phone: str | None = None,
    location: str | None = None,
    summary: str | None = None,
    skills: list | None = None,
    education: list | None = None,
    experience: list | None = None,
    preferences: dict | None = None,
) -> CandidateProfile:
    """Create a candidate profile and flush it to the current transaction."""

    candidate = CandidateProfile(
        full_name=full_name,
        email=email,
        phone=phone,
        location=location,
        summary=summary,
        skills=skills or [],
        education=education or [],
        experience=experience or [],
        preferences=preferences or {},
    )

    db.add(candidate)
    db.flush()

    return candidate


def get_candidate_by_id(
    db: Session,
    candidate_id: int,
) -> CandidateProfile | None:
    """Retrieve a candidate using their database ID."""

    return db.get(CandidateProfile, candidate_id)


def get_candidate_by_email(
    db: Session,
    email: str,
) -> CandidateProfile | None:
    """Retrieve a candidate using their email address."""

    statement = select(CandidateProfile).where(
        CandidateProfile.email == email
    )

    return db.scalar(statement)


def update_candidate(
    db: Session,
    candidate_id: int,
    **updates,
) -> CandidateProfile | None:
    """Update permitted candidate profile fields."""

    allowed_fields = {
        "full_name",
        "email",
        "phone",
        "location",
        "summary",
        "skills",
        "education",
        "experience",
        "preferences",
    }

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise ValueError(
            f"Unsupported candidate fields: {sorted(invalid_fields)}"
        )

    candidate = get_candidate_by_id(db, candidate_id)

    if candidate is None:
        return None

    for field, value in updates.items():
        setattr(candidate, field, value)

    db.flush()
    return candidate
