
from PySide6.QtWidgets import QLabel

from jobpilot.desktop.dashboard import DashboardShell


def test_dashboard_initialization(qapp):
    dashboard = DashboardShell()

    try:
        assert dashboard.navigation.count() == 0
        assert dashboard.page_stack.count() == 0
        assert dashboard.page_title.text() == "Overview"
    finally:
        dashboard.close()
        dashboard.deleteLater()
        qapp.processEvents()


def test_dashboard_page_registration_and_navigation(qapp):
    dashboard = DashboardShell()

    try:
        pages = [
            "Overview",
            "My Profile",
            "Job Discovery",
            "Applications",
            "Resume Studio",
            "AI Assistant",
        ]

        for title in pages:
            dashboard.add_page(title, QLabel(f"{title} Workspace"))

        assert dashboard.navigation.count() == 6
        assert dashboard.page_stack.count() == 6

        dashboard.set_current_page("Applications")
        assert dashboard.page_title.text() == "Applications"

        dashboard.set_current_page("AI Assistant")
        assert dashboard.page_title.text() == "AI Assistant"

    finally:
        dashboard.close()
        dashboard.deleteLater()
        qapp.processEvents()


def test_dashboard_rejects_duplicate_page(qapp):
    dashboard = DashboardShell()

    try:
        dashboard.add_page("Overview", QLabel("Overview"))

        import pytest

        with pytest.raises(ValueError, match="Page already exists"):
            dashboard.add_page("Overview", QLabel("Duplicate"))

    finally:
        dashboard.close()
        dashboard.deleteLater()
        qapp.processEvents()
