
import sys

from PySide6.QtWidgets import QApplication

from jobpilot.database.init_db import initialize_database
from jobpilot.desktop.window import JobPilotWindow


def main():
    app = QApplication(sys.argv)

    app.setApplicationName("JOBPILOT AI")
    app.setOrganizationName("JOBPILOT")

    # Initialize the local database before opening the dashboard.
    initialize_database()

    window = JobPilotWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
