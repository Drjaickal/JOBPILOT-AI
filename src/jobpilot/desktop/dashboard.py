
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QStackedWidget,
    QSplitter,
    QFrame,
    QSizePolicy,
)


class DashboardShell(QWidget):
    """Reusable split-layout workspace for JOBPILOT AI."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.pages = {}

        self.setup_ui()

    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        # Main horizontal splitter
        self.splitter = QSplitter(Qt.Orientation.Horizontal)

        # ---------------------------------
        # LEFT: Navigation sidebar
        # ---------------------------------

        self.sidebar = QFrame()
        self.sidebar.setMinimumWidth(180)
        self.sidebar.setMaximumWidth(300)

        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(12, 16, 12, 12)

        brand = QLabel("JOBPILOT AI")
        brand.setStyleSheet(
            "font-size: 19px; font-weight: bold; padding: 8px;"
        )

        tagline = QLabel("Career Workspace")
        tagline.setStyleSheet("padding-left: 8px;")

        self.navigation = QListWidget()
        self.navigation.setSpacing(4)
        self.navigation.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        sidebar_layout.addWidget(brand)
        sidebar_layout.addWidget(tagline)
        sidebar_layout.addSpacing(16)
        sidebar_layout.addWidget(self.navigation, 1)

        # ---------------------------------
        # RIGHT: Page workspace
        # ---------------------------------

        self.workspace = QFrame()

        workspace_layout = QVBoxLayout(self.workspace)
        workspace_layout.setContentsMargins(20, 18, 20, 18)

        self.page_title = QLabel("Overview")
        self.page_title.setStyleSheet(
            "font-size: 23px; font-weight: bold;"
        )

        self.page_stack = QStackedWidget()
        self.page_stack.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        workspace_layout.addWidget(self.page_title)
        workspace_layout.addSpacing(12)
        workspace_layout.addWidget(self.page_stack, 1)

        # ---------------------------------
        # Splitter configuration
        # ---------------------------------

        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.workspace)

        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([230, 850])

        root_layout.addWidget(self.splitter)

        # Navigation events
        self.navigation.currentRowChanged.connect(
            self.change_page
        )

    def add_page(self, title: str, page: QWidget):
        """Register a page in the sidebar and workspace."""

        if title in self.pages:
            raise ValueError(f"Page already exists: {title}")

        item = QListWidgetItem(title)

        self.navigation.addItem(item)
        self.page_stack.addWidget(page)

        self.pages[title] = page

        if self.navigation.count() == 1:
            self.navigation.setCurrentRow(0)

    def change_page(self, index: int):
        """Switch the active workspace page."""

        if index < 0 or index >= self.page_stack.count():
            return

        self.page_stack.setCurrentIndex(index)

        item = self.navigation.item(index)

        if item:
            self.page_title.setText(item.text())

    def set_current_page(self, title: str):
        """Navigate to a page by its title."""

        if title not in self.pages:
            raise ValueError(f"Unknown page: {title}")

        for index in range(self.navigation.count()):
            if self.navigation.item(index).text() == title:
                self.navigation.setCurrentRow(index)
                return
