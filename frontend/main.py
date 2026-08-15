import sys
from importlib import import_module
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase

from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from backend.services.settings_manager import SettingsManager
from frontend.components.sidebar import Sidebar
from frontend.components.topbar import TopBar
from frontend.components.command_palette import CommandPalette, QuickCommandController
from frontend.pages.assistant import AssistantPage
from frontend.styles.theme import APP_STYLESHEET


PAGE_TITLES = {
    "assistant": "Sentinel AI",
    "dashboard": "System Monitor",
    "processes": "Processes",
    "files": "Files",
    "applications": "Applications",
    "system": "System",
    "network": "Network",
    "terminal": "Terminal",
    "packages": "Packages",
    "plugins": "Plugins",
    "settings": "Settings",
}

PAGE_FACTORIES = {
    "dashboard": ("frontend.pages.system", "SystemPage"),
    "processes": ("frontend.pages.processes", "ProcessesPage"),
    "files": ("frontend.pages.files", "FilesPage"),
    "applications": ("frontend.pages.applications", "ApplicationsPage"),
    "system": ("frontend.pages.system", "SystemPage"),
    "network": ("frontend.pages.network", "NetworkPage"),
    "terminal": ("frontend.pages.terminal", "TerminalPage"),
    "packages": ("frontend.pages.packages", "PackagesPage"),
    "plugins": ("frontend.pages.plugins", "PluginsPage"),
    "settings": ("frontend.pages.settings", "SettingsPage"),
}


class PlaceholderPage(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)

        panel = QFrame()
        panel.setObjectName("placeholderPanel")

        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")

        message_label = QLabel(
            f"The {title} module will be implemented in the next phase."
        )
        message_label.setObjectName("pageSubtitle")
        message_label.setWordWrap(True)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(28, 28, 28, 28)
        panel_layout.addWidget(title_label)
        panel_layout.addWidget(message_label)
        panel_layout.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.addWidget(panel)


class SentinelWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Sentinel AI")
        self.setMinimumSize(1100, 700)
        self.resize(1360, 820)

        self.page_indexes: dict[str, int] = {}
        self.pages: dict[str, QWidget] = {}
        self.settings_manager = SettingsManager()
        self.user_settings = self.settings_manager.load()

        self._build_ui()
        self._configure_quick_command()
        self._apply_settings(self.user_settings)
        self.open_page(self._default_page())

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("applicationRoot")
        self.setCentralWidget(root)

        self.sidebar = Sidebar()
        self.topbar = TopBar()
        self.page_stack = QStackedWidget()

        self._create_pages()

        self.sidebar.page_selected.connect(self.open_page)
        self.sidebar.new_command_requested.connect(self._start_new_command)
        self.sidebar.profile_requested.connect(lambda: self.open_page("settings"))
        self.topbar.settings_requested.connect(lambda: self.open_page("settings"))
        self.topbar.command_requested.connect(self._plan_palette_command)

        workspace_layout = QHBoxLayout()
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)
        workspace_layout.addWidget(self.sidebar)
        workspace_layout.addWidget(self.page_stack, 1)

        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self.topbar)
        root_layout.addLayout(workspace_layout, 1)

    def _create_pages(self):
        self.assistant_page = AssistantPage()
        self.assistant_page.request_page.connect(self.open_page)
        self._add_page("assistant", self.assistant_page)

    def _add_page(self, page_name: str, page_widget: QWidget) -> None:
        self.page_indexes[page_name] = self.page_stack.addWidget(page_widget)
        self.pages[page_name] = page_widget

    def _get_page(self, page_name: str) -> QWidget | None:
        page = self.pages.get(page_name)
        if page is not None:
            return page

        factory = PAGE_FACTORIES.get(page_name)
        if factory is None:
            return None

        module_name, class_name = factory
        page_class = getattr(import_module(module_name), class_name)
        page = page_class()

        if page_name == "settings":
            page.settings_saved.connect(self._apply_settings)

        self._add_page(page_name, page)
        return page

    def _configure_quick_command(self):
        self.command_palette = CommandPalette(self)
        self.command_palette.command_submitted.connect(self._plan_palette_command)
        self.quick_command = QuickCommandController(
            QApplication.instance(),
            self.command_palette,
            self,
        )

    def _plan_palette_command(self, command: str):
        self.open_page("assistant")
        self.assistant_page.plan_command(command)

    def _start_new_command(self) -> None:
        self.open_page("assistant")
        self.assistant_page.start_new_command()

    def _apply_settings(self, settings: dict) -> None:
        self.user_settings = dict(settings)
        refresh_seconds = int(self.user_settings.get("refresh_interval_seconds", 5))
        self.assistant_page.set_refresh_interval(refresh_seconds)

    def _default_page(self) -> str:
        page_name = str(self.user_settings.get("default_page", "assistant"))
        return page_name if page_name in PAGE_TITLES else "assistant"

    def closeEvent(self, event):
        for index in range(self.page_stack.count()):
            page = self.page_stack.widget(index)
            shutdown = getattr(page, "shutdown_worker", None)
            if callable(shutdown):
                shutdown()
        self.quick_command.close()
        super().closeEvent(event)

    def open_page(self, page_name: str):
        page = self._get_page(page_name)
        if page is None:
            return

        self.page_stack.setCurrentWidget(page)
        self.topbar.set_page_title(PAGE_TITLES[page_name])
        self.sidebar.select_page(page_name)


def apply_theme(app: QApplication):
    windows_font = Path("C:/Windows/Fonts/segoeui.ttf")
    if windows_font.exists():
        QFontDatabase.addApplicationFont(str(windows_font))
    app.setFont(QFont("Segoe UI"))

    app.setStyleSheet(APP_STYLESHEET)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Sentinel AI")
    app.setOrganizationName("Sentinel AI")

    apply_theme(app)

    window = SentinelWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
