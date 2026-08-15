"""Compact quick-command palette and optional Windows global hotkey."""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import platform

from PySide6.QtCore import QAbstractNativeEventFilter, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout


class CommandPalette(QDialog):
    """A small command entry surface shown by Ctrl+Space."""

    command_submitted = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("commandPalette")
        self.setWindowTitle("Sentinel Quick Command")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setModal(False)
        self.setFixedWidth(520)

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Sentinel AI")
        title.setObjectName("paletteTitle")
        hint = QLabel("Ctrl + Space")
        hint.setObjectName("paletteHint")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(hint)

        self.input = QLineEdit()
        self.input.setObjectName("paletteInput")
        self.input.setPlaceholderText("What would you like me to do?")
        self.input.returnPressed.connect(self._submit)

        self.status = QLabel(
            "Type a task, then press Enter to open the execution plan."
        )
        self.status.setObjectName("paletteStatus")
        self.status.setWordWrap(True)

        submit = QPushButton("Plan task")
        submit.setObjectName("paletteSubmit")
        submit.clicked.connect(self._submit)

        layout.addLayout(header)
        layout.addWidget(self.input)
        layout.addWidget(self.status)
        layout.addWidget(submit)

    def show_palette(self) -> None:
        self.input.clear()
        self.status.setText("Type a task, then press Enter to open the execution plan.")
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()

    def _submit(self) -> None:
        command = self.input.text().strip()

        if not command:
            self.status.setText("Enter a command first.")
            return

        self.command_submitted.emit(command)
        self.hide()


class WindowsHotkeyFilter(QAbstractNativeEventFilter):
    """Receive the native Ctrl+Space event when Windows accepts registration."""

    HOTKEY_ID = 0x534E
    WM_HOTKEY = 0x0312
    MOD_CONTROL = 0x0002
    VK_SPACE = 0x20

    def __init__(self, on_hotkey) -> None:
        super().__init__()
        self._on_hotkey = on_hotkey
        self.is_registered = False

    def register(self) -> bool:
        if platform.system() != "Windows":
            return False

        try:
            self.is_registered = bool(
                ctypes.windll.user32.RegisterHotKey(
                    None,
                    self.HOTKEY_ID,
                    self.MOD_CONTROL,
                    self.VK_SPACE,
                )
            )
        except OSError:
            self.is_registered = False

        return self.is_registered

    def unregister(self) -> None:
        if self.is_registered and platform.system() == "Windows":
            ctypes.windll.user32.UnregisterHotKey(None, self.HOTKEY_ID)
            self.is_registered = False

    def nativeEventFilter(self, event_type, message) -> bool:
        if event_type != b"windows_generic_MSG":
            return False

        try:
            msg = ctypes.wintypes.MSG.from_address(int(message))
        except (TypeError, ValueError, OSError):
            return False

        if msg.message == self.WM_HOTKEY and msg.wParam == self.HOTKEY_ID:
            self._on_hotkey()
            return True

        return False


class QuickCommandController:
    """Attach palette triggers with a global Windows shortcut and app fallback."""

    def __init__(self, application, palette: CommandPalette, host_widget) -> None:
        self.application = application
        self.palette = palette
        self.native_filter = WindowsHotkeyFilter(self.palette.show_palette)
        self.application.installNativeEventFilter(self.native_filter)
        self.global_available = self.native_filter.register()
        self.app_shortcut = QShortcut(QKeySequence("Ctrl+Space"), host_widget)
        self.app_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self.app_shortcut.activated.connect(self.palette.show_palette)

    def close(self) -> None:
        self.application.removeNativeEventFilter(self.native_filter)
        self.native_filter.unregister()
