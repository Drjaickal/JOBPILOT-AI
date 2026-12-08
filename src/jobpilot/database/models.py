
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from jobpilot.database.base import Base


def utc_now():
    return datetime.now(timezone.utc)


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30))
    location: Mapped[str | None] = mapped_column(String(150))

    summary: Mapped[str | None] = mapped_column(Text)
    skills: Mapped[list] = mapped_column(JSON, default=list)
    education: Mapped[list] = mapped_column(JSON, default=list)
    experience: Mapped[list] = mapped_column(JSON, default=list)
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    applications: Mapped[list["Application"]] = relationship(
        back_populates="candidate"
    )

    resumes: Mapped[list["ResumeVersion"]] = relationship(
        back_populates="candidate"
    )

    github_projects: Mapped[list["GitHubProject"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255))

    description: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(String(100))
    source_url: Mapped[str | None] = mapped_column(
        String(1000), unique=True
    )

    employment_type: Mapped[str | None] = mapped_column(String(100))
    salary_min: Mapped[float | None] = mapped_column(Float)
    salary_max: Mapped[float | None] = mapped_column(Float)

    date_posted: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    applications: Mapped[list["Application"]] = relationship(
        back_populates="job"
    )

    resume_versions: Mapped[list["ResumeVersion"]] = relationship(
        back_populates="job"
    )


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id"), nullable=False
    )

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50), default="saved", nullable=False
    )

    approval_required: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    applied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    notes: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    candidate: Mapped["CandidateProfile"] = relationship(
        back_populates="applications"
    )

    job: Mapped["Job"] = relationship(
        back_populates="applications"
    )


class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id"), nullable=False
    )

    job_id: Mapped[int | None] = mapped_column(
        ForeignKey("jobs.id")
    )

    filename: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    file_path: Mapped[str] = mapped_column(
        String(1000), nullable=False
    )

    version_type: Mapped[str] = mapped_column(
        String(50), default="original", nullable=False
    )

    is_original: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    candidate: Mapped["CandidateProfile"] = relationship(
        back_populates="resumes"
    )

    job: Mapped["Job | None"] = relationship(
        back_populates="resume_versions"
    )


class GitHubProject(Base):
    """A GitHub repository imported into a candidate's project portfolio."""

    __tablename__ = "github_projects"

    __table_args__ = (
        UniqueConstraint(
            "candidate_id",
            "github_repo_id",
            name="uq_candidate_github_repo",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id"),
        nullable=False,
        index=True,
    )

    github_repo_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(Text)

    html_url: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    homepage: Mapped[str | None] = mapped_column(
        String(1000),
    )

    primary_language: Mapped[str | None] = mapped_column(
        String(100),
    )

    languages: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )

    topics: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    stars: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    forks: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    readme: Mapped[str | None] = mapped_column(Text)

    approved: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )

    candidate: Mapped["CandidateProfile"] = relationship(
        back_populates="github_projects",
    )
