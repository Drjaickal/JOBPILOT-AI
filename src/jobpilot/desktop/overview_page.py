
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QFrame,
)

from jobpilot.database import SessionLocal
from jobpilot.services.dashboard_service import (
    get_dashboard_statistics,
)


class StatCard(QFrame):
    """Reusable dashboard statistic card."""

    def __init__(self, title, parent=None):
        super().__init__(parent)

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setMinimumHeight(115)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("font-size: 13px;")

        self.value_label = QLabel("0")
        self.value_label.setStyleSheet(
            "font-size: 28px; font-weight: bold;"
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addStretch()


class OverviewPage(QWidget):
    """Live overview connected to the local SQLite database."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.stat_cards = {}

        self.setup_ui()
        self.refresh_statistics()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(18)

        # Welcome section
        heading = QLabel("Welcome to JOBPILOT AI")
        heading.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        description = QLabel(
            "Your local career command center."
        )

        # Refresh controls
        refresh_layout = QHBoxLayout()

        self.refresh_button = QPushButton(
            "Refresh Statistics"
        )
        self.refresh_button.clicked.connect(
            self.refresh_statistics
        )

        refresh_layout.addStretch()
        refresh_layout.addWidget(self.refresh_button)

        # Statistics cards
        grid = QGridLayout()
        grid.setSpacing(14)

        metrics = [
            ("Total Jobs", "total_jobs"),
            ("Applications", "total_applications"),
            ("Pending Approvals", "pending_approvals"),
            ("Interviews", "interviews"),
            ("Candidate Profiles", "total_candidates"),
        ]

        for index, (title, key) in enumerate(metrics):
            card = StatCard(title)
            self.stat_cards[key] = card

            row = index // 3
            column = index % 3

            grid.addWidget(card, row, column)

        # Database status
        self.database_status = QLabel(
            "Database: Checking..."
        )

        self.database_status.setStyleSheet(
            "font-size: 12px;"
        )

        layout.addWidget(heading)
        layout.addWidget(description)
        layout.addLayout(refresh_layout)
        layout.addLayout(grid)
        layout.addSpacing(10)
        layout.addWidget(self.database_status)
        layout.addStretch()

    def refresh_statistics(self):
        """Fetch current statistics from SQLite."""

        self.refresh_button.setEnabled(False)
        self.database_status.setText(
            "Database: Refreshing..."
        )

        try:
            with SessionLocal() as db:
                stats = get_dashboard_statistics(db)

            for key, value in stats.items():
                if key in self.stat_cards:
                    self.stat_cards[key].value_label.setText(
                        str(value)
                    )

            self.database_status.setText(
                "Database: Connected | Statistics updated"
            )

        except Exception as exc:
            self.database_status.setText(
                f"Database error: {exc}"
            )

        finally:
            self.refresh_button.setEnabled(True)
