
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
    QMessageBox,
)

from jobpilot.ai.ollama_client import OllamaClient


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


class JobPilotWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.client = OllamaClient()
        self.worker = None
        self.agent_running = False

        self.setWindowTitle("JOBPILOT AI")
        self.resize(1100, 750)

        self.setup_ui()
        self.check_connection()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(28, 24, 28, 24)
        main_layout.setSpacing(16)

        # Header
        header = QLabel("JOBPILOT AI")
        header.setStyleSheet(
            "font-size: 30px; font-weight: bold;"
        )

        subtitle = QLabel(
            "Your local AI-powered career assistant"
        )

        # Model status
        self.status = QLabel("Checking Ollama...")
        self.status.setStyleSheet("color: #fbbf24;")

        # Agent controls
        self.start_button = QPushButton("Start Agent")
        self.stop_button = QPushButton("Stop Agent")

        self.stop_button.setEnabled(False)

        self.start_button.clicked.connect(
            self.start_agent
        )
        self.stop_button.clicked.connect(
            self.stop_agent
        )

        controls = QHBoxLayout()
        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        controls.addStretch()

        # Activity console
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setPlaceholderText(
            "JOBPILOT AI activity will appear here..."
        )

        # AI prompt
        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText(
            "Ask Qwen3-4B something..."
        )
        self.prompt.returnPressed.connect(self.ask_ai)

        self.ask_button = QPushButton("Ask AI")
        self.ask_button.clicked.connect(self.ask_ai)

        prompt_layout = QHBoxLayout()
        prompt_layout.addWidget(self.prompt)
        prompt_layout.addWidget(self.ask_button)

        main_layout.addWidget(header)
        main_layout.addWidget(subtitle)
        main_layout.addWidget(self.status)
        main_layout.addLayout(controls)
        main_layout.addWidget(QLabel("AI Console"))
        main_layout.addWidget(self.console, 1)
        main_layout.addLayout(prompt_layout)

        # Styling
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #10141c;
                color: #f0f2f5;
                font-size: 14px;
            }

            QPushButton {
                background-color: #3949ab;
                color: white;
                padding: 11px 18px;
                border: none;
                border-radius: 7px;
            }

            QPushButton:hover {
                background-color: #536dfe;
            }

            QPushButton:disabled {
                background-color: #343a46;
                color: #999999;
            }

            QTextEdit, QLineEdit {
                background-color: #1b2230;
                border: 1px solid #394150;
                border-radius: 7px;
                padding: 10px;
                color: white;
            }

            QLabel {
                color: #e5e7eb;
            }
        """)

    def run_task(self, task, success_callback):
        if self.worker and self.worker.isRunning():
            return

        self.worker = AIWorker(task, self)

        self.worker.finished_result.connect(
            success_callback
        )

        self.worker.failed.connect(
            self.show_error
        )

        self.worker.start()

    def check_connection(self):
        self.status.setText("Checking local AI server...")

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
        self.status.setText(message)
        self.status.setStyleSheet("color: #4ade80;")

        self.console.append(
            "[SYSTEM] Ollama connection successful."
        )

    def start_agent(self):
        self.agent_running = True

        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

        self.console.append(
            "[SYSTEM] JOBPILOT AI started manually."
        )

    def stop_agent(self):
        self.agent_running = False

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

        self.console.append(
            "[SYSTEM] JOBPILOT AI stopped."
        )

    def ask_ai(self):
        prompt = self.prompt.text().strip()

        if not prompt:
            return

        if self.worker and self.worker.isRunning():
            self.console.append(
                "[SYSTEM] Another task is running."
            )
            return

        self.console.append(f"\nYOU:\n{prompt}")

        self.prompt.clear()
        self.ask_button.setEnabled(False)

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
            lambda: self.ask_button.setEnabled(True)
        )

        self.worker.start()

    def show_response(self, response):
        self.console.append(
            f"\nJOBPILOT AI:\n{response}\n"
        )

    def show_error(self, message):
        self.console.append(
            f"\n[ERROR] {message}\n"
        )
        self.status.setText("An operation failed.")
        self.status.setStyleSheet("color: #f87171;")

        self.ask_button.setEnabled(True)
