"""Manual stable-update check page for JOBPILOT AI."""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QMessageBox,
)

from jobpilot.services.update_service import UpdateInfo, UpdateService
from jobpilot.version import APP_VERSION, UPDATE_CHANNEL


class UpdateCheckWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, service: UpdateService, parent=None):
        super().__init__(parent)
        self.service = service

    def run(self):
        try:
            self.succeeded.emit(self.service.check_for_updates())
        except Exception as exc:
            self.failed.emit(str(exc))


class UpdatePage(QWidget):
    """Settings page for manually checking stable GitHub releases."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker: UpdateCheckWorker | None = None
        self.latest_release_url: str | None = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        heading = QLabel("Software Updates")
        heading.setStyleSheet("font-size: 22px; font-weight: bold;")

        description = QLabel(
            "Check for official JOBPILOT AI stable releases on GitHub. "
            "Update checks happen only when you click the button."
        )
        description.setWordWrap(True)

        self.current_version = QLabel(f"Installed version: v{APP_VERSION}")
        self.channel_label = QLabel(f"Release channel: {UPDATE_CHANNEL.title()}")
        self.status = QLabel("Update status: Not checked")
        self.status.setWordWrap(True)

        self.check_button = QPushButton("Check for Updates")
        self.check_button.setMinimumHeight(36)
        self.check_button.clicked.connect(self.check_for_updates)

        self.release_button = QPushButton("View Release on GitHub")
        self.release_button.setEnabled(False)
        self.release_button.clicked.connect(self.open_release_page)

        self.notes = QTextEdit()
        self.notes.setReadOnly(True)
        self.notes.setPlaceholderText(
            "Release notes and update details will appear here after a check."
        )

        buttons = QHBoxLayout()
        buttons.addWidget(self.check_button)
        buttons.addWidget(self.release_button)
        buttons.addStretch()

        layout.addWidget(heading)
        layout.addWidget(description)
        layout.addWidget(self.current_version)
        layout.addWidget(self.channel_label)
        layout.addWidget(self.status)
        layout.addLayout(buttons)
        layout.addWidget(QLabel("Release information"))
        layout.addWidget(self.notes, 1)
        layout.addStretch()

    def check_for_updates(self):
        if self.worker and self.worker.isRunning():
            return

        self.check_button.setEnabled(False)
        self.release_button.setEnabled(False)
        self.status.setText("Update status: Checking GitHub stable releases...")
        self.notes.clear()

        self.worker = UpdateCheckWorker(UpdateService(), self)
        self.worker.succeeded.connect(self._show_result)
        self.worker.failed.connect(self._show_error)
        self.worker.finished.connect(self._worker_finished)
        self.worker.start()

    def _show_result(self, info: UpdateInfo):
        self.latest_release_url = info.release_url
        self.release_button.setEnabled(True)

        published = info.published_at or "Not provided"
        asset_lines = []
        for asset in info.assets:
            size_mb = asset.size / (1024 * 1024)
            asset_lines.append(f"• {asset.name} ({size_mb:.1f} MB)")
        assets_text = "\n".join(asset_lines) if asset_lines else "No downloadable assets attached."

        if info.update_available:
            self.status.setText(
                f"Update available: v{info.latest_version} "
                f"(installed: v{info.current_version})"
            )
            QMessageBox.information(
                self,
                "JOBPILOT AI update available",
                f"Stable version v{info.latest_version} is available.\n\n"
                "Phase 1 only checks release information. Installation will "
                "be added in a later updater phase.",
            )
        else:
            self.status.setText(
                f"You're up to date. Installed version: v{info.current_version}"
            )

        self.notes.setPlainText(
            f"{info.release_name}\n"
            f"Version: v{info.latest_version}\n"
            f"Published: {published}\n"
            f"Channel: {info.channel.title()}\n\n"
            f"Release notes:\n{info.release_notes}\n\n"
            f"Release assets:\n{assets_text}\n\n"
            "Security note: Phase 1 does not download or execute release assets."
        )

    def _show_error(self, message: str):
        self.status.setText(f"Update check failed: {message}")
        self.notes.setPlainText(
            "No update was installed or downloaded.\n\n"
            f"Details: {message}"
        )

    def _worker_finished(self):
        self.check_button.setEnabled(True)

    def open_release_page(self):
        if self.latest_release_url:
            QDesktopServices.openUrl(QUrl(self.latest_release_url))
