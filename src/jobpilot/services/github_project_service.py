
from sqlalchemy import select
from sqlalchemy.orm import Session

from jobpilot.database.models import GitHubProject


def import_approved_repository(
    db: Session,
    *,
    candidate_id: int,
    repository: dict,
    readme: str = "",
    languages: dict | None = None,
    approved: bool = False,
) -> GitHubProject:
    """
    Import a repository only after explicit user approval.

    The caller must pass approved=True after the user
    reviews the repository.
    """

    if approved is not True:
        raise ValueError(
            "Repository must be explicitly approved before import."
        )

    required_fields = [
        "github_repo_id",
        "name",
        "full_name",
        "html_url",
    ]

    missing = [
        field for field in required_fields
        if not repository.get(field)
    ]

    if missing:
        raise ValueError(
            f"Repository is missing required fields: {missing}"
        )

    existing = db.scalar(
        select(GitHubProject).where(
            GitHubProject.candidate_id == candidate_id,
            GitHubProject.github_repo_id
            == repository["github_repo_id"],
        )
    )

    if existing:
        raise ValueError(
            "This GitHub repository has already been imported."
        )

    project = GitHubProject(
        candidate_id=candidate_id,
        github_repo_id=repository["github_repo_id"],
        name=repository["name"],
        full_name=repository["full_name"],
        description=repository.get("description"),
        html_url=repository["html_url"],
        homepage=repository.get("homepage"),
        primary_language=repository.get("primary_language"),
        languages=languages or {},
        topics=repository.get("topics", []),
        stars=repository.get("stars", 0),
        forks=repository.get("forks", 0),
        readme=readme,
        approved=True,
    )

    db.add(project)
    db.flush()

    return project


def get_candidate_projects(
    db: Session,
    candidate_id: int,
) -> list[GitHubProject]:
    statement = (
        select(GitHubProject)
        .where(
            GitHubProject.candidate_id == candidate_id,
            GitHubProject.approved.is_(True),
        )
        .order_by(GitHubProject.updated_at.desc())
    )

    return list(db.scalars(statement).all())
