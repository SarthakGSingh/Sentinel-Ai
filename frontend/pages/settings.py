"""Responsive preferences for the Sentinel desktop experience."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from backend.services.settings_manager import SettingsManager


class SettingsPage(QWidget):
    """Edit preferences that affect the current and next Sentinel session."""

    settings_saved = Signal(dict)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("settingsPage")
        self.manager = SettingsManager()
        self._build_ui()
        self._load_settings()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 28, 30, 28)
        layout.setSpacing(10)

        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Preferences for your Sentinel workspace.")
        subtitle.setObjectName("pageSubtitle")

        panel = QFrame()
        panel.setObjectName("settingsPanel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 22, 24, 22)
        panel_layout.setSpacing(18)

        form = QFormLayout()
        form.setHorizontalSpacing(30)
        form.setVerticalSpacing(16)

        self.refresh_input = QSpinBox()
        self.refresh_input.setObjectName("settingsControl")
        self.refresh_input.setRange(3, 60)
        self.refresh_input.setSuffix(" seconds")

        self.default_page_input = QComboBox()
        self.default_page_input.setObjectName("settingsControl")
        self.default_page_input.addItem("Home", "assistant")
        self.default_page_input.addItem("System", "system")
        self.default_page_input.addItem("Processes", "processes")
        self.default_page_input.addItem("Files", "files")
        self.default_page_input.addItem("Applications", "applications")
        self.default_page_input.addItem("Network", "network")
        self.default_page_input.addItem("Terminal", "terminal")

        self.safety_input = QComboBox()
        self.safety_input.setObjectName("settingsControl")
        self.safety_input.addItem("Standard", "standard")
        self.safety_input.addItem("Strict", "strict")

        form.addRow("Dashboard refresh", self.refresh_input)
        form.addRow("Startup view", self.default_page_input)
        form.addRow("Action safety", self.safety_input)

        save_button = QPushButton("Save preferences")
        save_button.setObjectName("primaryButton")
        save_button.clicked.connect(self._save_settings)

        self.status_label = QLabel("Changes apply when saved.")
        self.status_label.setObjectName("settingsStatus")

        panel_layout.addLayout(form)
        panel_layout.addWidget(save_button)
        panel_layout.addWidget(self.status_label)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)
        layout.addWidget(panel)
        layout.addStretch()

    def _load_settings(self) -> None:
        settings = self.manager.load()
        self.refresh_input.setValue(
            max(3, min(int(settings.get("refresh_interval_seconds", 5)), 60))
        )
        self._select_data(
            self.default_page_input,
            str(settings.get("default_page", "assistant")),
        )
        self._select_data(
            self.safety_input,
            str(settings.get("process_safety_mode", "standard")),
        )

    def _save_settings(self) -> None:
        current = self.manager.load()
        settings = {
            "theme": current.get("theme", "dark"),
            "refresh_interval_seconds": self.refresh_input.value(),
            "default_page": self.default_page_input.currentData(),
            "process_safety_mode": self.safety_input.currentData(),
        }

        try:
            self.manager.save(settings)
        except OSError as error:
            self.status_label.setText(f"Could not save preferences: {error}")
            return

        self.settings_saved.emit(settings)
        self.status_label.setText("Preferences saved.")

    @staticmethod
    def _select_data(combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        combo.setCurrentIndex(index if index >= 0 else 0)
