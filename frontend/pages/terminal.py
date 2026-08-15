"""Guarded diagnostic terminal presented as a focused console surface."""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget

from backend.services.terminal_runner import TerminalRunner
from frontend.components.sentinel_ui import SurfaceCard


class TerminalPage(QWidget):
    """Run Sentinel's read-only diagnostic commands in a terminal-like view."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("contentPage")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(12)

        title = QLabel("Terminal")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Run safe diagnostics without leaving Sentinel.")
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        console_card = SurfaceCard()
        tabs = QHBoxLayout()
        powershell_tab = QPushButton("PowerShell")
        powershell_tab.setObjectName("primaryButton")
        powershell_tab.setEnabled(False)
        command_tab = QPushButton("Command Prompt")
        command_tab.setObjectName("secondaryButton")
        command_tab.setEnabled(False)
        tabs.addWidget(powershell_tab)
        tabs.addWidget(command_tab)
        tabs.addStretch()
        console_card.content_layout.addLayout(tabs)

        self.output = QTextEdit()
        self.output.setObjectName("terminalConsole")
        self.output.setReadOnly(True)
        self.output.setPlainText("Sentinel terminal ready.\nPS C:\\Users\\Sarthak> ")
        console_card.content_layout.addWidget(self.output, 1)

        command_row = QHBoxLayout()
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Try: hostname, whoami, ipconfig, or where python")
        self.command_input.returnPressed.connect(self._run_command)

        self.run_button = QPushButton("Run")
        self.run_button.setObjectName("primaryButton")
        self.run_button.clicked.connect(self._run_command)
        command_row.addWidget(self.command_input, 1)
        command_row.addWidget(self.run_button)
        console_card.content_layout.addLayout(command_row)

        layout.addWidget(console_card, 1)

    def _run_command(self) -> None:
        command = self.command_input.text().strip()
        if not command:
            return

        result = TerminalRunner.run(command)
        self.output.append(f"\nPS C:\\Users\\Sarthak> {command}")
        if result.get("output"):
            self.output.append(str(result["output"]).rstrip())
        if result.get("error"):
            self.output.append(str(result["error"]).rstrip())
        self.command_input.clear()
