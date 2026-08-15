"""Visual application launcher grid for Sentinel."""

from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from backend.services.app_launcher import AppLauncher
from frontend.components.sentinel_ui import AppTile, SurfaceCard


class ApplicationsPage(QWidget):
    """Launch Sentinel's allowlisted applications from a compact grid."""

    GLYPHS = {
        "Chrome": ("C", "orange"),
        "Notepad": ("N", "blue"),
        "Calculator": ("=", "green"),
        "Paint": ("P", "violet"),
        "File Explorer": ("F", "orange"),
        "Command Prompt": (">", "green"),
        "PowerShell": ("_", "blue"),
        "Task Manager": ("T", "violet"),
        "VS Code": ("V", "blue"),
    }

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("contentPage")
        self.apps = AppLauncher.list_applications()
        self._build_ui()
        self._render_apps()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(12)

        header = QHBoxLayout()
        copy = QVBoxLayout()
        copy.setSpacing(3)
        title = QLabel("Applications")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Launch the tools you use every day.")
        subtitle.setObjectName("pageSubtitle")
        copy.addWidget(title)
        copy.addWidget(subtitle)
        header.addLayout(copy)
        header.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search applications...")
        self.search_input.setMaximumWidth(240)
        self.search_input.textChanged.connect(self._render_apps)
        header.addWidget(self.search_input)
        layout.addLayout(header)

        card = SurfaceCard()
        card.content_layout.addWidget(self._section_label("All Applications"))
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(10)
        self.grid.setVerticalSpacing(10)
        card.content_layout.addLayout(self.grid)
        card.content_layout.addStretch()

        self.status_label = QLabel("Select an application to launch.")
        self.status_label.setObjectName("mutedLabel")
        card.content_layout.addWidget(self.status_label)
        layout.addWidget(card, 1)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def _render_apps(self) -> None:
        self._clear_grid()
        query = self.search_input.text().strip().lower()
        visible = [
            app
            for app in self.apps
            if query in app["name"].lower() or query in app["category"].lower()
        ]

        for index, app in enumerate(visible):
            name = app["name"]
            glyph, accent = self.GLYPHS.get(name, (name[:1].upper(), "blue"))
            tile = AppTile(glyph, name, app["category"], accent)
            tile.clicked.connect(lambda selected=name: self._confirm_launch(selected))
            self.grid.addWidget(tile, index // 4, index % 4)
            self.grid.setColumnStretch(index % 4, 1)

        self.status_label.setText(f"{len(visible)} applications available.")

    def _confirm_launch(self, name: str) -> None:
        response = QMessageBox.question(
            self,
            "Launch Application",
            f"Open {name}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if response != QMessageBox.StandardButton.Yes:
            self.status_label.setText("Launch cancelled.")
            return

        result = AppLauncher.launch(name)
        self.status_label.setText(str(result["message"]))

    def _clear_grid(self) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
