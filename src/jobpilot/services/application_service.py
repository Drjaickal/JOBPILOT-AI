
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from jobpilot.database.models import Application


def utc_now():
    return datetime.now(timezone.utc)


def create_application(
    db: Session,
    *,
    candidate_id: int,
    job_id: int,
) -> Application:
    """Create an application in saved status."""

    existing = db.scalar(
        select(Application).where(
            Application.candidate_id == candidate_id,
            Application.job_id == job_id,
        )
    )

    if existing:
        raise ValueError("Application already exists for this job.")

    application = Application(
        candidate_id=candidate_id,
        job_id=job_id,
        status="saved",
        approval_required=True,
    )

    db.add(application)
    db.flush()

    return application


def get_application(
    db: Session,
    application_id: int,
) -> Application | None:
    return db.get(Application, application_id)


def get_candidate_applications(
    db: Session,
    candidate_id: int,
) -> list[Application]:
    statement = (
        select(Application)
        .where(Application.candidate_id == candidate_id)
        .order_by(Application.created_at.desc())
    )

    return list(db.scalars(statement).all())


def request_approval(
    db: Session,
    application_id: int,
) -> Application:
    """Move a saved application into the approval queue."""

    application = get_application(db, application_id)

    if application is None:
        raise ValueError("Application not found.")

    if application.status != "saved":
        raise ValueError("Only saved applications can request approval.")

    application.status = "pending_approval"
    db.flush()

    return application


def approve_application(
    db: Session,
    application_id: int,
) -> Application:
    """Record explicit user approval."""

    application = get_application(db, application_id)

    if application is None:
        raise ValueError("Application not found.")

    if application.status != "pending_approval":
        raise ValueError("Application is not awaiting approval.")

    application.status = "approved"
    application.approved_at = utc_now()

    db.flush()
    return application


def mark_application_applied(
    db: Session,
    application_id: int,
) -> Application:
    """
    Record that the user has submitted the application externally.

    This function does not submit an application to any job portal.
    """

    application = get_application(db, application_id)

    if application is None:
        raise ValueError("Application not found.")

    if application.status != "approved":
        raise ValueError("User approval is required before applying.")

    if application.approval_required and not application.approved_at:
        raise ValueError("Explicit user approval is missing.")

    application.status = "applied"
    application.applied_at = utc_now()

    db.flush()
    return application


def mark_application_interview(
    db: Session,
    application_id: int,
) -> Application:
    application = get_application(db, application_id)

    if application is None:
        raise ValueError("Application not found.")

    if application.status != "applied":
        raise ValueError("Only applied jobs can move to interview.")

    application.status = "interview"
    db.flush()

    return application


def mark_application_rejected(
    db: Session,
    application_id: int,
) -> Application:
    application = get_application(db, application_id)

    if application is None:
        raise ValueError("Application not found.")

    allowed_statuses = {"pending_approval", "applied", "interview"}

    if application.status not in allowed_statuses:
        raise ValueError(
            f"Cannot reject an application in status: {application.status}"
        )

    application.status = "rejected"
    db.flush()

    return application
