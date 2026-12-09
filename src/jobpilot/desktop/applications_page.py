"""Application tracker UI backed by the existing application service."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QListWidget, QListWidgetItem, QTextEdit, QMessageBox, QGroupBox
)
from sqlalchemy import select

from jobpilot.database import SessionLocal
from jobpilot.database.models import CandidateProfile, Application
from jobpilot.services.application_service import (
    get_candidate_applications,
    request_approval,
    approve_application,
    mark_application_applied,
    mark_application_interview,
    mark_application_rejected,
)


class ApplicationsPage(QWidget):
    """Review and track applications; never submits to an external portal."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._applications: list[Application] = []
        self._build_ui()
        self._load_candidates()
        self.refresh_applications()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(12)

        heading = QLabel("Applications Tracker")
        heading.setStyleSheet("font-size: 22px; font-weight: bold;")
        outer.addWidget(heading)
        outer.addWidget(QLabel(
            "Track saved opportunities and approval status. "
            "'Mark as Applied' records an application you submitted externally; "
            "it does not submit a portal form."
        ))

        row = QHBoxLayout()
        row.addWidget(QLabel("Candidate profile:"))
        self.candidate_combo = QComboBox()
        self.candidate_combo.currentIndexChanged.connect(self.refresh_applications)
        row.addWidget(self.candidate_combo, 1)
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_applications)
        row.addWidget(self.refresh_button)
        outer.addLayout(row)

        split = QHBoxLayout()
        self.application_list = QListWidget()
        self.application_list.currentRowChanged.connect(self._show_selected)
        split.addWidget(self.application_list, 1)

        detail_column = QVBoxLayout()
        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText("Select an application.")
        detail_column.addWidget(self.details, 1)

        actions = QGroupBox("Application actions")
        actions_layout = QVBoxLayout(actions)
        self.request_button = QPushButton("Request Approval")
        self.approve_button = QPushButton("Approve Application")
        self.applied_button = QPushButton("Mark as Applied (I submitted externally)")
        self.interview_button = QPushButton("Mark Interview")
        self.reject_button = QPushButton("Mark Rejected")
        for button in (
            self.request_button, self.approve_button, self.applied_button,
            self.interview_button, self.reject_button
        ):
            actions_layout.addWidget(button)
        self.request_button.clicked.connect(
            lambda: self._perform_transition(request_approval, "Approval requested.")
        )
        self.approve_button.clicked.connect(
            lambda: self._confirm_approval()
        )
        self.applied_button.clicked.connect(
            lambda: self._confirm_mark_applied()
        )
        self.interview_button.clicked.connect(
            lambda: self._perform_transition(mark_application_interview, "Marked as interview.")
        )
        self.reject_button.clicked.connect(
            lambda: self._perform_transition(mark_application_rejected, "Marked as rejected.")
        )
        detail_column.addWidget(actions)
        split.addLayout(detail_column, 2)
        outer.addLayout(split, 1)

    def _load_candidates(self):
        self.candidate_combo.blockSignals(True)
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
        self.candidate_combo.blockSignals(False)

    def refresh_applications(self):
        candidate_id = self.candidate_combo.currentData()
        self.application_list.clear()
        self.details.clear()
        self._applications = []
        if candidate_id is None:
            self.details.setPlainText("Create a candidate profile in My Profile first.")
            return

        db = SessionLocal()
        try:
            self._applications = get_candidate_applications(db, int(candidate_id))
            # Eagerly read the related job fields while the session is open.
            rows = [
                (app.id, app.status, app.job.title, app.job.company, app.created_at)
                for app in self._applications
            ]
        except Exception as exc:
            QMessageBox.critical(self, "Could not load applications", str(exc))
            rows = []
        finally:
            db.close()

        for app_id, status, title, company, created_at in rows:
            item = QListWidgetItem(f"#{app_id}  [{status}]  {title} — {company}")
            item.setData(Qt.ItemDataRole.UserRole, app_id)
            self.application_list.addItem(item)
        if self._applications:
            self.application_list.setCurrentRow(0)
        else:
            self.details.setPlainText("No applications yet. Save a job from Job Discovery.")

    def _selected_application_id(self):
        row = self.application_list.currentRow()
        if row < 0 or row >= len(self._applications):
            return None
        return self._applications[row].id

    def _show_selected(self, row: int):
        if row < 0 or row >= len(self._applications):
            self._set_action_states(None)
            return
        app = self._applications[row]
        db = SessionLocal()
        try:
            fresh = db.get(Application, app.id)
            if fresh is None:
                return
            job = fresh.job
            candidate = fresh.candidate
            self.details.setPlainText(
                f"Application #{fresh.id}\n"
                f"Role: {job.title}\nCompany: {job.company}\n"
                f"Location: {job.location or 'Not specified'}\n"
                f"Status: {fresh.status}\n"
                f"Candidate: {candidate.full_name}\n"
                f"Created: {fresh.created_at}\n"
                f"Approved at: {fresh.approved_at or 'Not approved'}\n"
                f"Applied at: {fresh.applied_at or 'Not marked applied'}\n\n"
                f"Job URL: {job.source_url or 'Not provided'}\n\n"
                f"Notes: {fresh.notes or 'None'}"
            )
            status = fresh.status
        finally:
            db.close()
        self._set_action_states(status)

    def _set_action_states(self, status):
        self.request_button.setEnabled(status == "saved")
        self.approve_button.setEnabled(status == "pending_approval")
        self.applied_button.setEnabled(status == "approved")
        self.interview_button.setEnabled(status == "applied")
        self.reject_button.setEnabled(status in {"pending_approval", "applied", "interview"})

    def _perform_transition(self, service_function, success_message):
        app_id = self._selected_application_id()
        if app_id is None:
            return
        db = SessionLocal()
        try:
            service_function(db, app_id)
            db.commit()
        except Exception as exc:
            db.rollback()
            QMessageBox.warning(self, "Action not completed", str(exc))
            return
        finally:
            db.close()
        self.refresh_applications()
        QMessageBox.information(self, "Application updated", success_message)

    def _confirm_approval(self):
        app_id = self._selected_application_id()
        if app_id is None:
            return
        answer = QMessageBox.question(
            self, "Confirm approval",
            "Do you explicitly approve this application for the next step?\n\n"
            "This records your approval. It does not submit anything to a job portal.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._perform_transition(approve_application, "Your approval has been recorded.")

    def _confirm_mark_applied(self):
        app_id = self._selected_application_id()
        if app_id is None:
            return
        answer = QMessageBox.question(
            self, "Confirm external submission",
            "Have you personally submitted this application on the employer's website?\n\n"
            "This only records that fact in JOBPILOT AI; it will not submit a form.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._perform_transition(
                mark_application_applied,
                "Application marked as externally submitted."
            )
