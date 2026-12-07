
import sys

from PySide6.QtWidgets import QApplication

from jobpilot.desktop.window import JobPilotWindow


def main():
    app = QApplication(sys.argv)

    app.setApplicationName("JOBPILOT AI")
    app.setOrganizationName("JOBPILOT")

    window = JobPilotWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
