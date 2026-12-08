
from jobpilot.database.init_db import initialize_database
from jobpilot.desktop.overview_page import OverviewPage


def test_overview_page_initialization(qapp):
    initialize_database()

    page = OverviewPage()

    try:
        assert len(page.stat_cards) == 5

        expected_cards = {
            "total_jobs",
            "total_applications",
            "pending_approvals",
            "interviews",
            "total_candidates",
        }

        assert set(page.stat_cards.keys()) == expected_cards

    finally:
        page.close()
        page.deleteLater()
        qapp.processEvents()


def test_overview_statistics_are_valid_numbers(qapp):
    initialize_database()

    page = OverviewPage()

    try:
        for key, card in page.stat_cards.items():
            value = int(card.value_label.text())
            assert value >= 0, f"Invalid statistic: {key}"

    finally:
        page.close()
        page.deleteLater()
        qapp.processEvents()


def test_overview_database_connection_status(qapp):
    initialize_database()

    page = OverviewPage()

    try:
        assert "Connected" in page.database_status.text()

    finally:
        page.close()
        page.deleteLater()
        qapp.processEvents()


def test_overview_statistics_refresh(qapp):
    initialize_database()

    page = OverviewPage()

    try:
        page.refresh_statistics()

        assert page.refresh_button.isEnabled()
        assert "Connected" in page.database_status.text()

    finally:
        page.close()
        page.deleteLater()
        qapp.processEvents()
