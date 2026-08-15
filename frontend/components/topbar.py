"""Global compact top bar for Sentinel."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget


class TopBar(QWidget):
    settings_requested = Signal()
    command_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("topbar")
        self.setFixedHeight(52)
        self._build_ui()

    def _build_ui(self) -> None:
        self.title_label = QLabel("Home")
        self.title_label.setObjectName("topbarTitle")

        self.search_input = QLineEdit()
        self.search_input.setObjectName("topSearch")
        self.search_input.setPlaceholderText("Search or type a command...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self._submit_search)
        self.search_input.setMaximumWidth(360)

        help_button = QPushButton("?")
        help_button.setObjectName("topIconButton")
        help_button.setToolTip("Help and keyboard shortcuts")

        activity_button = QPushButton("O")
        activity_button.setObjectName("topIconButton")
        activity_button.setToolTip("Recent Sentinel activity")

        settings_button = QPushButton("G")
        settings_button.setObjectName("topIconButton")
        settings_button.setToolTip("Open settings")
        settings_button.clicked.connect(self.settings_requested.emit)

        user_button = QPushButton("S")
        user_button.setObjectName("topAvatarButton")
        user_button.setToolTip("Sarthak")
        user_button.clicked.connect(self.settings_requested.emit)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(8)
        layout.addWidget(self.title_label)
        layout.addStretch(1)
        layout.addWidget(self.search_input)
        layout.addStretch(1)
        layout.addWidget(help_button)
        layout.addWidget(activity_button)
        layout.addWidget(settings_button)
        layout.addWidget(user_button)

    def _submit_search(self) -> None:
        command = self.search_input.text().strip()
        if command:
            self.command_requested.emit(command)
            self.search_input.clear()

    def set_page_title(self, title: str) -> None:
        self.title_label.setText(title)
