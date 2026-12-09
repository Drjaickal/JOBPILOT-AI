"""Manual job discovery and saved-job workflow for JOBPILOT AI."""
from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QComboBox, QListWidget, QListWidgetItem,
    QMessageBox, QSplitter, QGroupBox
)
from sqlalchemy import select

from jobpilot.database import SessionLocal
from jobpilot.database.models import CandidateProfile, Job
from jobpilot.services.job_service import create_job, search_jobs
from jobpilot.services.application_service import create_application
from jobpilot.services.youth4work_job_service import Youth4workJobService, posted_date


class LiveJobSearchWorker(QThread):
    """Perform provider HTTP requests away from the Qt UI thread."""
    succeeded = Signal(dict)
    failed = Signal(str)

    def __init__(self, *, query: str, city: str, job_type: str, parent=None):
        super().__init__(parent)
        self.query = query
        self.city = city
        self.job_type = job_type

    def run(self):
        try:
            result = Youth4workJobService().search_jobs(
                query=self.query, city=self.city, job_type=self.job_type, page=1
            )
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class JobDiscoveryPage(QWidget):
    """Create/import job records manually, search them, and save applications."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._jobs: list[Job] = []
        self._live_worker = None
        self._build_ui()
        self._load_candidates()
        self.refresh_jobs()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(12)

        heading = QLabel("Job Discovery")
        heading.setStyleSheet("font-size: 22px; font-weight: bold;")
        outer.addWidget(heading)
        outer.addWidget(QLabel(
            "Search local jobs or live Youth4work listings, then save suitable roles "
            "to your application tracker."
        ))

        candidate_row = QHBoxLayout()
        candidate_row.addWidget(QLabel("Candidate profile:"))
        self.candidate_combo = QComboBox()
        self.candidate_combo.setMinimumWidth(260)
        candidate_row.addWidget(self.candidate_combo, 1)
        outer.addLayout(candidate_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        search_group = QGroupBox("Search jobs")
        search_form = QFormLayout(search_group)
        self.search_title = QLineEdit()
        self.search_company = QLineEdit()
        self.search_location = QLineEdit()
        self.search_type = QComboBox()
        self.search_type.addItems(["Any", "Internship", "Full-time", "Part-time", "Contract"])
        search_form.addRow("Role / keyword", self.search_title)
        search_form.addRow("Company", self.search_company)
        search_form.addRow("Location", self.search_location)
        search_form.addRow("Employment", self.search_type)
        search_buttons = QHBoxLayout()
        self.search_button = QPushButton("Search")
        self.clear_search_button = QPushButton("Clear")
        self.live_search_button = QPushButton("Search Live Jobs")
        self.search_button.clicked.connect(self.refresh_jobs)
        self.live_search_button.clicked.connect(self.search_live_jobs)
        self.clear_search_button.clicked.connect(self._clear_search)
        search_buttons.addWidget(self.search_button)
        search_buttons.addWidget(self.live_search_button)
        search_buttons.addWidget(self.clear_search_button)
        search_form.addRow(search_buttons)
        left_layout.addWidget(search_group)

        self.jobs_list = QListWidget()
        self.jobs_list.currentRowChanged.connect(self._show_selected_job)
        left_layout.addWidget(QLabel("Available jobs"))
        left_layout.addWidget(self.jobs_list, 1)

        action_row = QHBoxLayout()
        self.save_application_button = QPushButton("Save to Applications")
        self.save_application_button.clicked.connect(self.save_selected_job)
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_jobs)
        action_row.addWidget(self.save_application_button)
        action_row.addWidget(self.refresh_button)
        left_layout.addLayout(action_row)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        add_group = QGroupBox("Add a job manually")
        add_form = QFormLayout(add_group)
        self.job_title = QLineEdit()
        self.job_company = QLineEdit()
        self.job_location = QLineEdit()
        self.job_type = QComboBox()
        self.job_type.addItems(["Internship", "Full-time", "Part-time", "Contract", "Other"])
        self.job_source = QLineEdit()
        self.job_url = QLineEdit()
        self.job_description = QTextEdit()
        self.job_description.setMaximumHeight(130)
        self.job_description.setPlaceholderText("Paste the job description here...")
        add_form.addRow("Job title *", self.job_title)
        add_form.addRow("Company *", self.job_company)
        add_form.addRow("Location", self.job_location)
        add_form.addRow("Employment type", self.job_type)
        add_form.addRow("Source", self.job_source)
        add_form.addRow("Job URL", self.job_url)
        add_form.addRow("Description", self.job_description)
        self.add_job_button = QPushButton("Add Job")
        self.add_job_button.clicked.connect(self.add_job)
        add_form.addRow(self.add_job_button)
        right_layout.addWidget(add_group)

        right_layout.addWidget(QLabel("Selected job details"))
        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText("Select a job to inspect its details.")
        right_layout.addWidget(self.details, 1)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        outer.addWidget(splitter, 1)

    def _load_candidates(self):
        self.candidate_combo.clear()
        db = SessionLocal()
        try:
            candidates = list(db.scalars(
                select(CandidateProfile).order_by(CandidateProfile.full_name.asc())
            ).all())
            for candidate in candidates:
                label = candidate.full_name
                if candidate.email:
                    label += f" ({candidate.email})"
                self.candidate_combo.addItem(label, candidate.id)
        finally:
            db.close()

        if not self.candidate_combo.count():
            self.candidate_combo.addItem("No candidate profile found", None)
            self.candidate_combo.setEnabled(False)

    def _clear_search(self):
        self.search_title.clear()
        self.search_company.clear()
        self.search_location.clear()
        self.search_type.setCurrentIndex(0)
        self.refresh_jobs()

    def refresh_jobs(self):
        db = SessionLocal()
        try:
            employment = self.search_type.currentText()
            self._jobs = search_jobs(
                db,
                title=self.search_title.text().strip() or None,
                company=self.search_company.text().strip() or None,
                location=self.search_location.text().strip() or None,
                employment_type=None if employment == "Any" else employment,
                limit=200,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Job search failed", str(exc))
            self._jobs = []
        finally:
            db.close()

        self.jobs_list.clear()
        for job in self._jobs:
            location = f" | {job.location}" if job.location else ""
            item = QListWidgetItem(f"{job.title} — {job.company}{location}")
            item.setData(Qt.ItemDataRole.UserRole, job.id)
            self.jobs_list.addItem(item)

        if self._jobs:
            self.jobs_list.setCurrentRow(0)
        else:
            self.details.setPlainText("No jobs found. Add a job or clear your filters.")


    def search_live_jobs(self):
        query = self.search_title.text().strip()
        city = self.search_location.text().strip()
        selected = self.search_type.currentText()
        type_map = {
            "Any": "",
            "Internship": "internship",
            "Full-time": "full-time",
            "Part-time": "part-time",
            "Contract": "",
        }
        job_type = type_map.get(selected, "")
        if selected == "Contract":
            QMessageBox.information(
                self, "Provider filter",
                "Youth4work does not expose a Contract filter. Searching without that filter."
            )

        self.live_search_button.setEnabled(False)
        self.live_search_button.setText("Searching...")
        self._live_worker = LiveJobSearchWorker(
            query=query, city=city, job_type=job_type, parent=self
        )
        self._live_worker.succeeded.connect(self._handle_live_results)
        self._live_worker.failed.connect(self._handle_live_error)
        self._live_worker.finished.connect(self._live_search_finished)
        self._live_worker.start()

    def _live_search_finished(self):
        self.live_search_button.setEnabled(True)
        self.live_search_button.setText("Search Live Jobs")
        self._live_worker = None

    def _handle_live_error(self, message: str):
        QMessageBox.warning(self, "Live job search failed", message)

    def _handle_live_results(self, result: dict):
        jobs = result.get("jobs", [])
        if not jobs:
            QMessageBox.information(
                self, "No matching listings",
                "Youth4work returned no matching listings for this query. "
                "Try a broader keyword or another city."
            )
            return

        imported = 0
        duplicates = 0
        errors = []
        db = SessionLocal()
        try:
            for item in jobs:
                details = [
                    f"Provider: Youth4work",
                    f"Provider job ID: {item.get('provider_id') or 'Not supplied'}",
                    f"Experience: {item.get('experience') or 'Not specified'}",
                    f"Skills: {item.get('skills') or 'Not specified'}",
                    f"Salary (LPA): {item.get('salary_lakhs_per_year') or 'Not disclosed'}",
                    f"Posted: {item.get('posted') or 'Not specified'}",
                ]
                if item.get("summary"):
                    details.append(f"Summary: {item['summary']}")
                try:
                    create_job(
                        db,
                        title=item["title"],
                        company=item["company"],
                        location=item.get("location"),
                        description="\n".join(details),
                        source="Youth4work",
                        source_url=item["url"],
                        employment_type=item.get("employment_type"),
                        date_posted=posted_date(item.get("posted")),
                    )
                    imported += 1
                except ValueError as exc:
                    if "already exists" in str(exc).lower():
                        duplicates += 1
                    else:
                        errors.append(str(exc))
            db.commit()
        except Exception as exc:
            db.rollback()
            QMessageBox.critical(self, "Could not save live listings", str(exc))
            return
        finally:
            db.close()

        self.refresh_jobs()
        message = (
            f"Provider: Youth4work\n"
            f"Listings returned: {len(jobs)}\n"
            f"New listings saved locally: {imported}\n"
            f"Duplicates skipped: {duplicates}\n"
            f"Page: {result.get('page', 1)}\n\n"
            "Open each listing's source link to verify current availability "
            "and apply on the employer/provider website."
        )
        if result.get("browse_all"):
            message += f"\n\nBrowse all: {result['browse_all']}"
        if errors:
            message += "\n\nSome records could not be saved:\n" + "\n".join(errors[:3])
        QMessageBox.information(self, "Live search complete", message)

    def _show_selected_job(self, row: int):
        if row < 0 or row >= len(self._jobs):
            return
        job = self._jobs[row]
        description = job.description or "No description provided."
        self.details.setPlainText(
            f"{job.title}\n{job.company}\n"
            f"Location: {job.location or 'Not specified'}\n"
            f"Employment: {job.employment_type or 'Not specified'}\n"
            f"Source: {job.source or 'Manual'}\n"
            f"URL: {job.source_url or 'Not provided'}\n\n"
            f"DESCRIPTION\n{description}"
        )

    def add_job(self):
        title = self.job_title.text().strip()
        company = self.job_company.text().strip()
        if not title or not company:
            QMessageBox.warning(self, "Missing details", "Job title and company are required.")
            return

        source_url = self.job_url.text().strip() or None
        db = SessionLocal()
        try:
            job = create_job(
                db,
                title=title,
                company=company,
                location=self.job_location.text().strip() or None,
                description=self.job_description.toPlainText().strip() or None,
                source=self.job_source.text().strip() or "Manual",
                source_url=source_url,
                employment_type=self.job_type.currentText(),
            )
            db.commit()
            created_id = job.id
        except ValueError as exc:
            db.rollback()
            QMessageBox.warning(self, "Job not added", str(exc))
            return
        except Exception as exc:
            db.rollback()
            QMessageBox.critical(self, "Job not added", str(exc))
            return
        finally:
            db.close()

        self.job_title.clear()
        self.job_company.clear()
        self.job_location.clear()
        self.job_source.clear()
        self.job_url.clear()
        self.job_description.clear()
        self.refresh_jobs()
        for row, job in enumerate(self._jobs):
            if job.id == created_id:
                self.jobs_list.setCurrentRow(row)
                break
        QMessageBox.information(self, "Job added", "The job was saved to your local job library.")

    def save_selected_job(self):
        row = self.jobs_list.currentRow()
        if row < 0 or row >= len(self._jobs):
            QMessageBox.information(self, "Select a job", "Choose a job first.")
            return
        candidate_id = self.candidate_combo.currentData()
        if candidate_id is None:
            QMessageBox.warning(
                self, "Candidate profile required",
                "Create a candidate profile in My Profile before saving applications."
            )
            return

        job_id = self._jobs[row].id
        db = SessionLocal()
        try:
            application = create_application(
                db, candidate_id=int(candidate_id), job_id=job_id
            )
            db.commit()
            application_id = application.id
        except ValueError as exc:
            db.rollback()
            QMessageBox.information(self, "Application not created", str(exc))
            return
        except Exception as exc:
            db.rollback()
            QMessageBox.critical(self, "Application not created", str(exc))
            return
        finally:
            db.close()

        QMessageBox.information(
            self, "Job saved",
            f"Application #{application_id} created with status 'saved'. "
            "Open Applications to review it."
        )
