

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QLineEdit,
    QFrame,
)

from jobpilot.ai.ollama_client import OllamaClient
from jobpilot.desktop.dashboard import DashboardShell
from jobpilot.desktop.overview_page import OverviewPage
from jobpilot.desktop.profile_page import ProfilePage
from jobpilot.desktop.github_projects_page import GitHubProjectsPage

class AIWorker(QThread):
    finished_result = Signal(str)
    failed = Signal(str)

    def __init__(self, task, parent=None):
        super().__init__(parent)
        self.task = task

    def run(self):
        try:
            result = self.task()
            self.finished_result.emit(str(result))
        except Exception as exc:
            self.failed.emit(str(exc))


class AIAssistantPage(QWidget):
    """Existing Ollama chat interface, now inside the dashboard."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setup_ui()
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(12)

        description = QLabel(
            "Your local AI-powered career assistant"
        )

        self.status = QLabel("Checking Ollama...")
        self.status.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        controls = QHBoxLayout()

        self.start_button = QPushButton("Start Agent")
        self.stop_button = QPushButton("Stop Agent")
        self.stop_button.setEnabled(False)

        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        controls.addStretch()

        console_label = QLabel("AI Console")

        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setPlaceholderText(
            "JOBPILOT AI activity will appear here..."
        )

        prompt_layout = QHBoxLayout()

        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText(
            "Ask Qwen3-4B something..."
        )

        self.ask_button = QPushButton("Ask AI")

        prompt_layout.addWidget(self.prompt, 1)
        prompt_layout.addWidget(self.ask_button)

        layout.addWidget(description)
        layout.addWidget(self.status)
        layout.addLayout(controls)
        layout.addWidget(console_label)
        layout.addWidget(self.console, 1)
        layout.addLayout(prompt_layout)


class PlaceholderPage(QWidget):
    """Temporary page until its real feature is implemented."""

    def __init__(self, title, description, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        heading = QLabel(title)
        heading.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        message = QLabel(description)
        message.setWordWrap(True)

        layout.addWidget(heading)
        layout.addWidget(message)
        layout.addStretch()


class JobPilotWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.client = OllamaClient()
        self.worker = None
        self.agent_running = False

        self.setWindowTitle("JOBPILOT AI")
        self.resize(1250, 800)
        self.setMinimumSize(850, 600)

        self.setup_ui()
        self.connect_signals()
        self.check_connection()

    def setup_ui(self):
        # Main split dashboard
        self.dashboard = DashboardShell()
        self.setCentralWidget(self.dashboard)

        # Register dashboard pages
        self.overview_page = OverviewPage()

        self.dashboard.add_page(
            "Overview",
            self.overview_page,
        )
        # GitHub Projects
        self.github_projects_page = GitHubProjectsPage()

        self.dashboard.add_page(
            "GitHub Projects",
         self.github_projects_page,
            )

        self.profile_page = ProfilePage()

        self.dashboard.add_page(
            "My Profile",
            self.profile_page,
        )

        self.dashboard.add_page(
            "Job Discovery",
            PlaceholderPage(
                "Job Discovery",
                "Search and organize internship, graduate "
                "and full-time opportunities.",
            ),
        )

        self.dashboard.add_page(
            "Applications",
            PlaceholderPage(
                "Applications Tracker",
                "Track saved jobs, pending approvals, applications "
                "and interview progress.",
            ),
        )

        self.dashboard.add_page(
            "Resume Studio",
            PlaceholderPage(
                "Resume Studio",
                "Manage your original resume and job-specific "
                "resume versions.",
            ),
        )

        # Preserve the existing AI assistant functionality
        self.ai_page = AIAssistantPage()

        self.dashboard.add_page(
            "AI Assistant",
            self.ai_page,
        )

        self.dashboard.add_page(
            "Settings",
            PlaceholderPage(
                "Settings",
                "Configure Ollama, model preferences, "
                "database and notifications.",
            ),
        )

    def connect_signals(self):
        self.ai_page.start_button.clicked.connect(
            self.start_agent
        )

        self.ai_page.stop_button.clicked.connect(
            self.stop_agent
        )

        self.ai_page.ask_button.clicked.connect(
            self.ask_ai
        )

        self.ai_page.prompt.returnPressed.connect(
            self.ask_ai
        )

    def run_task(self, task, success_callback):
        if self.worker and self.worker.isRunning():
            return False

        self.worker = AIWorker(task, self)

        self.worker.finished_result.connect(
            success_callback
        )

        self.worker.failed.connect(
            self.show_error
        )

        self.worker.start()
        return True

    def check_connection(self):
        self.ai_page.status.setText(
            "Checking local AI server..."
        )

        def check():
            if not self.client.health_check():
                raise ConnectionError(
                    "Ollama is not responding."
                )

            models = self.client.list_models()

            if self.client.model not in models:
                raise RuntimeError(
                    f"Model {self.client.model} not found. "
                    "Run ollama pull qwen3:4b."
                )

            return f"Connected | Model: {self.client.model}"

        self.run_task(check, self.connection_success)

    def connection_success(self, message):
        self.ai_page.status.setText(message)

        self.ai_page.console.append(
            "[SYSTEM] Ollama connection successful."
        )

    def start_agent(self):
        self.agent_running = True

        self.ai_page.start_button.setEnabled(False)
        self.ai_page.stop_button.setEnabled(True)

        self.ai_page.console.append(
            "[SYSTEM] JOBPILOT AI started manually."
        )

    def stop_agent(self):
        self.agent_running = False

        self.ai_page.start_button.setEnabled(True)
        self.ai_page.stop_button.setEnabled(False)

        self.ai_page.console.append(
            "[SYSTEM] JOBPILOT AI stopped."
        )

    def ask_ai(self):
        prompt = self.ai_page.prompt.text().strip()

        if not prompt:
            return

        if self.worker and self.worker.isRunning():
            self.ai_page.console.append(
                "[SYSTEM] Another task is running."
            )
            return

        self.ai_page.console.append(
            f"\nYOU:\n{prompt}"
        )

        self.ai_page.prompt.clear()
        self.ai_page.ask_button.setEnabled(False)

        def ask():
            return self.client.chat(prompt)

        self.worker = AIWorker(ask, self)

        self.worker.finished_result.connect(
            self.show_response
        )

        self.worker.failed.connect(
            self.show_error
        )

        self.worker.finished.connect(
            lambda: self.ai_page.ask_button.setEnabled(True)
        )

        self.worker.start()

    def show_response(self, response):
        self.ai_page.console.append(
            f"\nJOBPILOT AI:\n{response}\n"
        )

    def show_error(self, message):
        self.ai_page.console.append(
            f"\n[ERROR] {message}\n"
        )

        self.ai_page.status.setText(
            "An operation failed."
        )
