from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QTextEdit, QMessageBox, QSplitter,
    QGroupBox, QFormLayout, QCheckBox,
)
from sqlalchemy import select

from jobpilot.database import SessionLocal
from jobpilot.database.models import CandidateProfile
from jobpilot.services.github_project_service import import_approved_repository
from jobpilot.services.github_workflow import GitHubWorkflow


class TaskWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, task: Callable[[], Any], parent=None):
        super().__init__(parent)
        self.task = task

    def run(self):
        try:
            self.succeeded.emit(self.task())
        except Exception as exc:
            self.failed.emit(str(exc))


class GitHubProjectsPage(QWidget):
    """GitHub discovery, local source analysis, review and explicit import."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.repositories: list[dict] = []
        self.selected_repository: dict | None = None
        self.analysis_bundle: dict | None = None
        self.worker: TaskWorker | None = None
        self.workflow: GitHubWorkflow | None = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        intro = QLabel(
            "Discover public GitHub repositories, inspect source files, "
            "and analyze them locally with Qwen3-4B. Nothing is imported "
            "until you explicitly approve it."
        )
        intro.setWordWrap(True)
        root.addWidget(intro)

        connection = QGroupBox("GitHub connection")
        form = QFormLayout(connection)
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("GitHub username")
        self.token_input = QLineEdit()
        self.token_input.setPlaceholderText("Optional Personal Access Token")
        self.token_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.show_token = QCheckBox("Show token")
        self.show_token.toggled.connect(
            lambda checked: self.token_input.setEchoMode(
                QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
            )
        )
        token_row = QHBoxLayout()
        token_row.addWidget(self.token_input, 1)
        token_row.addWidget(self.show_token)
        form.addRow("Username", self.username_input)
        form.addRow("Optional token", token_row)
        root.addWidget(connection)

        actions = QHBoxLayout()
        self.discover_button = QPushButton("Discover repositories")
        self.analyze_button = QPushButton("Inspect + Analyze selected")
        self.import_button = QPushButton("Approve & Import")
        self.analyze_button.setEnabled(False)
        self.import_button.setEnabled(False)
        actions.addWidget(self.discover_button)
        actions.addWidget(self.analyze_button)
        actions.addWidget(self.import_button)
        root.addLayout(actions)

        split = QSplitter()
        self.repository_list = QListWidget()
        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText("Repository and analysis details appear here.")
        split.addWidget(self.repository_list)
        split.addWidget(self.details)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 2)
        root.addWidget(split, 1)

        self.status = QLabel("Ready. Username-only access works for public repositories.")
        self.status.setWordWrap(True)
        root.addWidget(self.status)

        self.discover_button.clicked.connect(self.discover_repositories)
        self.repository_list.currentRowChanged.connect(self.select_repository)
        self.analyze_button.clicked.connect(self.analyze_selected)
        self.import_button.clicked.connect(self.approve_and_import)

    def _start_task(self, task: Callable[[], Any], on_success: Callable[[Any], None]):
        if self.worker and self.worker.isRunning():
            self.status.setText("Another GitHub task is already running.")
            return
        self._set_busy(True)
        self.worker = TaskWorker(task, self)
        self.worker.succeeded.connect(on_success)
        self.worker.failed.connect(self._task_failed)
        self.worker.finished.connect(lambda: self._set_busy(False))
        self.worker.start()

    def _set_busy(self, busy: bool):
        self.discover_button.setEnabled(not busy)
        self.analyze_button.setEnabled(
            not busy and self.selected_repository is not None
        )
        self.import_button.setEnabled(
            not busy and bool(
                self.analysis_bundle
                and self.analysis_bundle["result"].get("ready_for_human_review")
            )
        )

    def discover_repositories(self):
        username = self.username_input.text().strip()
        if not username:
            QMessageBox.warning(self, "GitHub", "Enter a GitHub username.")
            return

        token = self.token_input.text().strip() or None
        self.status.setText("Discovering public repositories…")

        def task():
            workflow = GitHubWorkflow.with_token(token)
            try:
                repositories = workflow.discover(username, limit=100)
                return repositories
            finally:
                workflow.close()

        self._start_task(task, self._show_repositories)

    def _show_repositories(self, repositories: list[dict]):
        self.repositories = repositories
        self.repository_list.clear()
        self.selected_repository = None
        self.analysis_bundle = None
        self.details.clear()

        for repo in repositories:
            fork_label = " · fork" if repo.get("is_fork") else ""
            language = repo.get("primary_language") or "Unknown language"
            description = repo.get("description") or "No description"
            item = QListWidgetItem(
                f"{repo.get('name', 'Unknown')}  |  {language}{fork_label}\n"
                f"{description[:110]}"
            )
            self.repository_list.addItem(item)

        self.status.setText(f"Found {len(repositories)} public repositories.")
        self.analyze_button.setEnabled(bool(repositories))
        if repositories:
            self.repository_list.setCurrentRow(0)

    def select_repository(self, row: int):
        if row < 0 or row >= len(self.repositories):
            self.selected_repository = None
            self.analyze_button.setEnabled(False)
            return
        self.selected_repository = self.repositories[row]
        repo = self.selected_repository
        self.analysis_bundle = None
        self.import_button.setEnabled(False)
        self.analyze_button.setEnabled(True)
        self.details.setPlainText(
            f"{repo.get('full_name')}\n"
            f"{repo.get('html_url')}\n\n"
            f"Description: {repo.get('description') or 'Not provided'}\n"
            f"Primary language: {repo.get('primary_language') or 'Unknown'}\n"
            f"Stars: {repo.get('stars', 0)} | Forks: {repo.get('forks', 0)}\n"
            f"Fork: {'Yes' if repo.get('is_fork') else 'No'}\n"
            f"Default branch: {repo.get('default_branch') or 'Unknown'}\n\n"
            "Select 'Inspect + Analyze selected' to inspect source files "
            "and run local model analysis."
        )

    def analyze_selected(self):
        if not self.selected_repository:
            return
        repo = dict(self.selected_repository)
        token = self.token_input.text().strip() or None
        self.status.setText(
            f"Inspecting {repo.get('full_name')} and running local analysis… "
            "This can take several minutes."
        )

        def task():
            workflow = GitHubWorkflow.with_token(token)
            try:
                return workflow.analyze(repo)
            finally:
                workflow.close()

        self._start_task(task, self._show_analysis)

    def _show_analysis(self, bundle: dict):
        self.analysis_bundle = bundle
        result = bundle["result"]
        analysis = result["analysis"]
        ready = result.get("ready_for_human_review", False)

        lines = [
            f"Repository: {analysis.repository}",
            f"Fork: {'Yes' if bundle['repository'].get('is_fork') else 'No'}",
            "",
            "PROJECT SUMMARY",
            f"{analysis.project_summary.title}\n{analysis.project_summary.description}",
            "",
            "PROBLEM STATEMENT",
            f"{analysis.problem_statement.title}\n{analysis.problem_statement.description}",
            "",
            "ARCHITECTURE",
            f"{analysis.architecture.title}\n{analysis.architecture.description}",
            "",
            "TECHNOLOGY STACK",
        ]
        lines.extend(
            f"• {item.name} ({item.category})"
            for item in analysis.technology_stack
        )
        lines.extend(["", "FEATURES"])
        lines.extend(f"• {item.title}: {item.description}" for item in analysis.features)
        lines.extend(["", "RESUME BULLETS — REVIEW BEFORE USE"])
        lines.extend(f"• {item.text}" for item in analysis.resume_bullets)
        lines.extend([
            "",
            "EVIDENCE CHECK",
            f"Verified: {result.get('evidence_verified', 0)} / "
            f"{result.get('evidence_total', 0)}",
            result.get("verification_note", ""),
            "",
            "LIMITATIONS",
            *[f"• {item}" for item in analysis.limitations],
            "",
            "UNKNOWNS",
            *[f"• {item}" for item in analysis.unknowns],
            "",
            "WARNINGS",
            *[f"• {item}" for item in result.get("warnings", [])],
            "",
            "HUMAN REVIEW STATUS: "
            + ("Ready for your review" if ready else "Not ready — inspect warnings/evidence"),
            "",
            "Note: Exact quotation matching does not prove semantic correctness, "
            "candidate authorship, or ownership. Review every claim yourself.",
        ])
        self.details.setPlainText("\n".join(lines))
        self.import_button.setEnabled(bool(ready))
        self.status.setText(
            "Analysis complete. Review the evidence before approving."
            if ready else
            "Analysis complete, but automated checks did not pass. Import is disabled."
        )

    def approve_and_import(self):
        if not self.analysis_bundle or not self.selected_repository:
            return
        result = self.analysis_bundle["result"]
        if not result.get("ready_for_human_review"):
            QMessageBox.warning(
                self, "Approval blocked",
                "The analysis is not ready for human review. Resolve warnings first."
            )
            return

        email, ok = self._ask_candidate_email()
        if not ok:
            return
        if not email:
            QMessageBox.warning(self, "Candidate profile", "Enter the profile email.")
            return

        confirmation = QMessageBox.question(
            self,
            "Confirm repository import",
            "You are approving this repository for your JOBPILOT profile:\n\n"
            f"{self.selected_repository.get('full_name')}\n\n"
            "The analysis is evidence-checked but still requires your judgment. "
            "Continue with import?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmation != QMessageBox.StandardButton.Yes:
            return

        repo = dict(self.selected_repository)
        bundle = self.analysis_bundle

        def task():
            with SessionLocal() as db:
                candidate = db.scalar(
                    select(CandidateProfile).where(
                        CandidateProfile.email == email.lower()
                    )
                )
                if candidate is None:
                    raise ValueError(
                        "No candidate profile found for that email. "
                        "Create or save your profile first."
                    )
                project = import_approved_repository(
                    db,
                    candidate_id=candidate.id,
                    repository=repo,
                    readme=bundle.get("readme", ""),
                    languages=bundle.get("languages", {}),
                    approved=True,
                )
                db.commit()
                return project.full_name

        self.status.setText("Importing approved repository…")
        self._start_task(task, self._import_success)

    def _ask_candidate_email(self):
        from PySide6.QtWidgets import QInputDialog
        email, ok = QInputDialog.getText(
            self, "Candidate profile", "Email address of the profile to update:"
        )
        return email.strip(), ok

    def _import_success(self, full_name: str):
        self.status.setText(f"Approved repository imported: {full_name}")
        QMessageBox.information(
            self, "JOBPILOT AI", f"{full_name} was imported into your profile."
        )
        self.import_button.setEnabled(False)

    def _task_failed(self, message: str):
        self.status.setText(f"Task failed: {message}")
        QMessageBox.warning(self, "GitHub integration", message)
