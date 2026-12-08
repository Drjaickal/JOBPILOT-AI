
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from jobpilot.database.models import (
    Application,
    CandidateProfile,
    Job,
)


def get_dashboard_statistics(db: Session) -> dict:
    """Return live statistics for the JOBPILOT dashboard."""

    total_jobs = db.scalar(
        select(func.count()).select_from(Job)
    ) or 0

    total_applications = db.scalar(
        select(func.count()).select_from(Application)
    ) or 0

    pending_approvals = db.scalar(
        select(func.count()).select_from(Application).where(
            Application.status == "pending_approval"
        )
    ) or 0

    interviews = db.scalar(
        select(func.count()).select_from(Application).where(
            Application.status == "interview"
        )
    ) or 0

    total_candidates = db.scalar(
        select(func.count()).select_from(CandidateProfile)
    ) or 0

    return {
        "total_jobs": total_jobs,
        "total_applications": total_applications,
        "pending_approvals": pending_approvals,
        "interviews": interviews,
        "total_candidates": total_candidates,
    }
