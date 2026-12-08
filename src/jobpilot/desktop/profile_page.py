
import shutil
import uuid

from pathlib import Path

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QComboBox,
    QMessageBox,
    QGroupBox,
    QFileDialog,
    QScrollArea,
)

from sqlalchemy import select

from jobpilot.database import SessionLocal
from jobpilot.database.models import ResumeVersion

from jobpilot.services.candidate_service import (
    create_candidate,
    get_candidate_by_email,
    update_candidate,
)


def split_values(value: str) -> list[str]:
    """Convert comma-separated input into a clean list."""
    return [
        item.strip()
        for item in value.split(",")
        if item.strip()
    ]


def split_lines(value: str) -> list[str]:
    """Convert multiline input into a clean list."""
    return [
        item.strip()
        for item in value.splitlines()
        if item.strip()
    ]


class ProfilePage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setup_ui()

    def setup_ui(self):
        # Scrollable page
        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(8, 8, 8, 16)
        root.setSpacing(14)

        scroll.setWidget(content)
        page_layout.addWidget(scroll)

        # Header
        heading = QLabel("Candidate Profile")
        heading.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        description = QLabel(
            "Manage your professional information, "
            "career preferences and master resume."
        )
        description.setWordWrap(True)

        # Personal information
        personal_group = QGroupBox("Personal Information")
        personal_form = QFormLayout(personal_group)

        self.name_input = QLineEdit()
        self.email_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.location_input = QLineEdit()

        self.name_input.setPlaceholderText("Full name")
        self.email_input.setPlaceholderText("Email address")
        self.phone_input.setPlaceholderText("Phone number")
        self.location_input.setPlaceholderText("City, Country")

        personal_form.addRow("Full Name *", self.name_input)
        personal_form.addRow("Email *", self.email_input)
        personal_form.addRow("Phone", self.phone_input)
        personal_form.addRow("Location", self.location_input)

        # Professional information
        professional_group = QGroupBox(
            "Professional Information"
        )
        professional_form = QFormLayout(professional_group)

        self.summary_input = QTextEdit()
        self.summary_input.setMaximumHeight(85)
        self.summary_input.setPlaceholderText(
            "Write a short professional summary..."
        )

        self.skills_input = QLineEdit()
        self.skills_input.setPlaceholderText(
            "Python, Java, React, SQL"
        )

        self.education_input = QTextEdit()
        self.education_input.setMaximumHeight(85)
        self.education_input.setPlaceholderText(
            "Enter one education entry per line..."
        )

        self.experience_input = QTextEdit()
        self.experience_input.setMaximumHeight(85)
        self.experience_input.setPlaceholderText(
            "Enter one experience entry per line..."
        )

        professional_form.addRow(
            "Summary",
            self.summary_input,
        )
        professional_form.addRow(
            "Technical Skills",
            self.skills_input,
        )
        professional_form.addRow(
            "Education",
            self.education_input,
        )
        professional_form.addRow(
            "Experience",
            self.experience_input,
        )

        # Master resume
        resume_group = QGroupBox("Master Resume")
        resume_layout = QVBoxLayout(resume_group)

        resume_description = QLabel(
            "Upload your original resume in PDF format. "
            "JOBPILOT will use it as the source for "
            "future job-specific resume versions."
        )
        resume_description.setWordWrap(True)

        self.resume_status = QLabel(
            "Save your candidate profile to upload a resume."
        )
        self.resume_status.setWordWrap(True)

        self.upload_resume_button = QPushButton(
            "Upload Master Resume (PDF)"
        )

        self.upload_resume_button.clicked.connect(
            self.upload_master_resume
        )

        resume_layout.addWidget(resume_description)
        resume_layout.addWidget(self.resume_status)
        resume_layout.addWidget(self.upload_resume_button)

        # Job preferences
        preferences_group = QGroupBox("Job Preferences")
        preferences_form = QFormLayout(preferences_group)

        self.roles_input = QLineEdit()
        self.roles_input.setPlaceholderText(
            "SDE Intern, AI Engineer, Graduate Engineer"
        )

        self.preferred_locations_input = QLineEdit()
        self.preferred_locations_input.setPlaceholderText(
            "Bangalore, Pune, Gurgaon, Remote"
        )

        self.work_modes_input = QLineEdit()
        self.work_modes_input.setPlaceholderText(
            "Remote, Hybrid, On-site"
        )

        self.employment_types_input = QLineEdit()
        self.employment_types_input.setPlaceholderText(
            "Internship, Full-time"
        )

        self.availability_input = QComboBox()
        self.availability_input.addItems([
            "Not specified",
            "Immediately",
            "Within 15 days",
            "Within 30 days",
            "Within 60 days",
            "Within 90 days",
        ])

        preferences_form.addRow(
            "Preferred Roles",
            self.roles_input,
        )
        preferences_form.addRow(
            "Preferred Locations",
            self.preferred_locations_input,
        )
        preferences_form.addRow(
            "Work Modes",
            self.work_modes_input,
        )
        preferences_form.addRow(
            "Employment Types",
            self.employment_types_input,
        )
        preferences_form.addRow(
            "Joining Availability",
            self.availability_input,
        )

        # Actions
        actions = QHBoxLayout()

        self.load_button = QPushButton("Load Profile")
        self.save_button = QPushButton("Save Profile")
        self.clear_button = QPushButton("Clear Form")

        self.load_button.clicked.connect(self.load_profile)
        self.save_button.clicked.connect(self.save_profile)
        self.clear_button.clicked.connect(self.clear_form)

        actions.addWidget(self.load_button)
        actions.addWidget(self.save_button)
        actions.addWidget(self.clear_button)
        actions.addStretch()

        self.status_label = QLabel("No profile loaded.")
        self.status_label.setWordWrap(True)

        # Assemble page
        root.addWidget(heading)
        root.addWidget(description)
        root.addWidget(personal_group)
        root.addWidget(professional_group)
        root.addWidget(resume_group)
        root.addWidget(preferences_group)
        root.addLayout(actions)
        root.addWidget(self.status_label)
        root.addStretch()

    def collect_profile_data(self) -> dict:
        return {
            "full_name": self.name_input.text().strip(),
            "email": self.email_input.text().strip().lower(),
            "phone": self.phone_input.text().strip() or None,
            "location": self.location_input.text().strip() or None,
            "summary": (
                self.summary_input.toPlainText().strip() or None
            ),
            "skills": split_values(self.skills_input.text()),
            "education": split_lines(
                self.education_input.toPlainText()
            ),
            "experience": split_lines(
                self.experience_input.toPlainText()
            ),
            "preferences": {
                "roles": split_values(self.roles_input.text()),
                "preferred_locations": split_values(
                    self.preferred_locations_input.text()
                ),
                "work_modes": split_values(
                    self.work_modes_input.text()
                ),
                "employment_types": split_values(
                    self.employment_types_input.text()
                ),
                "availability": (
                    self.availability_input.currentText()
                ),
            },
        }

    def load_profile(self):
        email = self.email_input.text().strip().lower()

        if not email:
            self.show_message(
                "Enter your email address to load your profile."
            )
            return

        try:
            with SessionLocal() as db:
                candidate = get_candidate_by_email(db, email)

                if candidate is None:
                    self.status_label.setText(
                        "No existing profile found for this email."
                    )
                    return

                self.populate_form(candidate)
                candidate_id = candidate.id

            self.refresh_resume_status(candidate_id)

            self.status_label.setText(
                f"Profile loaded successfully. ID: {candidate_id}"
            )

        except Exception as exc:
            self.show_message(
                f"Could not load profile: {exc}"
            )

    def save_profile(self):
        data = self.collect_profile_data()

        if not data["full_name"]:
            self.show_message("Full name is required.")
            return

        if (
            not data["email"]
            or "@" not in data["email"]
            or "." not in data["email"].split("@")[-1]
        ):
            self.show_message("Enter a valid email address.")
            return

        try:
            with SessionLocal() as db:
                candidate = get_candidate_by_email(
                    db,
                    data["email"],
                )

                if candidate:
                    candidate = update_candidate(
                        db,
                        candidate.id,
                        **data,
                    )
                    action = "updated"
                else:
                    candidate = create_candidate(
                        db,
                        **data,
                    )
                    action = "created"

                db.commit()
                candidate_id = candidate.id

            self.status_label.setText(
                f"Profile {action} successfully. "
                f"Profile ID: {candidate_id}"
            )

            self.refresh_resume_status(candidate_id)

        except Exception as exc:
            self.show_message(
                f"Could not save profile: {exc}"
            )

    def populate_form(self, candidate):
        self.name_input.setText(candidate.full_name)
        self.email_input.setText(candidate.email or "")
        self.phone_input.setText(candidate.phone or "")
        self.location_input.setText(candidate.location or "")
        self.summary_input.setPlainText(
            candidate.summary or ""
        )

        self.skills_input.setText(
            ", ".join(candidate.skills or [])
        )

        self.education_input.setPlainText(
            "\n".join(candidate.education or [])
        )

        self.experience_input.setPlainText(
            "\n".join(candidate.experience or [])
        )

        preferences = candidate.preferences or {}

        self.roles_input.setText(
            ", ".join(preferences.get("roles", []))
        )

        self.preferred_locations_input.setText(
            ", ".join(
                preferences.get("preferred_locations", [])
            )
        )

        self.work_modes_input.setText(
            ", ".join(preferences.get("work_modes", []))
        )

        self.employment_types_input.setText(
            ", ".join(
                preferences.get("employment_types", [])
            )
        )

        availability = preferences.get(
            "availability",
            "Not specified",
        )

        index = self.availability_input.findText(availability)

        if index >= 0:
            self.availability_input.setCurrentIndex(index)

    def refresh_resume_status(self, candidate_id: int):
        """Display the currently registered original resume."""

        try:
            with SessionLocal() as db:
                statement = select(ResumeVersion).where(
                    ResumeVersion.candidate_id == candidate_id,
                    ResumeVersion.is_original.is_(True),
                )

                resume = db.scalar(statement)

                if resume:
                    self.resume_status.setText(
                        f"Master Resume: {resume.filename}\n"
                        "Status: Registered locally"
                    )
                    self.upload_resume_button.setText(
                        "Master Resume Already Uploaded"
                    )
                    self.upload_resume_button.setEnabled(False)
                else:
                    self.resume_status.setText(
                        "No master resume uploaded yet."
                    )
                    self.upload_resume_button.setText(
                        "Upload Master Resume (PDF)"
                    )
                    self.upload_resume_button.setEnabled(True)

        except Exception as exc:
            self.resume_status.setText(
                f"Could not check resume status: {exc}"
            )

    def upload_master_resume(self):
        email = self.email_input.text().strip().lower()

        if not email:
            self.show_message(
                "Enter your email address first."
            )
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Master Resume",
            "",
            "PDF Files (*.pdf)",
        )

        if not file_path:
            return

        source = Path(file_path)

        if not source.is_file() or source.suffix.lower() != ".pdf":
            self.show_message(
                "Please select a valid PDF file."
            )
            return

        # Basic PDF signature validation
        try:
            with source.open("rb") as pdf_file:
                if pdf_file.read(5) != b"%PDF-":
                    self.show_message(
                        "The selected file is not a valid PDF."
                    )
                    return
        except OSError as exc:
            self.show_message(
                f"Could not read the selected file: {exc}"
            )
            return

        destination = None

        try:
            with SessionLocal() as db:
                candidate = get_candidate_by_email(db, email)

                if candidate is None:
                    self.show_message(
                        "Save your candidate profile before "
                        "uploading a master resume."
                    )
                    return

                candidate_id = candidate.id

                existing_statement = select(
                    ResumeVersion
                ).where(
                    ResumeVersion.candidate_id == candidate_id,
                    ResumeVersion.is_original.is_(True),
                )

                existing_resume = db.scalar(
                    existing_statement
                )

                if existing_resume:
                    self.show_message(
                        "A master resume is already registered. "
                        "We will implement safe resume replacement "
                        "as a separate feature."
                    )
                    self.refresh_resume_status(candidate_id)
                    return

                project_root = Path(__file__).resolve().parents[3]

                resume_directory = (
                    project_root
                    / "data"
                    / "resumes"
                    / str(candidate_id)
                )

                resume_directory.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                filename = (
                    f"master_{uuid.uuid4().hex[:12]}.pdf"
                )

                destination = resume_directory / filename

                # Copy the file; never modify the user's original.
                shutil.copy2(source, destination)

                try:
                    resume = ResumeVersion(
                        candidate_id=candidate_id,
                        job_id=None,
                        filename=source.name,
                        file_path=str(destination.resolve()),
                        version_type="original",
                        is_original=True,
                    )

                    db.add(resume)
                    db.commit()

                except Exception:
                    db.rollback()
                    raise

            self.refresh_resume_status(candidate_id)

            self.status_label.setText(
                "Master resume uploaded and registered successfully."
            )

            QMessageBox.information(
                self,
                "JOBPILOT AI",
                "Your master resume has been uploaded successfully.\n\n"
                "The original file on your computer was not modified.",
            )

        except Exception as exc:
            # Remove copied file if registration failed.
            if destination and destination.exists():
                try:
                    destination.unlink()
                except OSError:
                    pass

            self.show_message(
                f"Resume upload failed: {exc}"
            )

    def clear_form(self):
        self.name_input.clear()
        self.email_input.clear()
        self.phone_input.clear()
        self.location_input.clear()
        self.summary_input.clear()
        self.skills_input.clear()
        self.education_input.clear()
        self.experience_input.clear()
        self.roles_input.clear()
        self.preferred_locations_input.clear()
        self.work_modes_input.clear()
        self.employment_types_input.clear()
        self.availability_input.setCurrentIndex(0)

        self.resume_status.setText(
            "Save or load a profile to check its master resume."
        )

        self.upload_resume_button.setText(
            "Upload Master Resume (PDF)"
        )
        self.upload_resume_button.setEnabled(True)

        self.status_label.setText("Form cleared.")

    def show_message(self, message):
        QMessageBox.warning(
            self,
            "JOBPILOT AI",
            message,
        )
