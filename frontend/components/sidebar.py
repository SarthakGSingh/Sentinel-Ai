"""Sentinel's icon-led navigation rail."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QPushButton, QSpacerItem, QSizePolicy, QVBoxLayout, QWidget

from frontend.components.sentinel_ui import GlyphBadge


class Sidebar(QWidget):
    """Compact navigation matching the Sentinel reference shell."""

    page_selected = Signal(str)
    new_command_requested = Signal()
    profile_requested = Signal()
    collapsed_changed = Signal(bool)

    NAVIGATION_ITEMS = [
        ("H", "Home", "assistant"),
        ("F", "Files", "files"),
        ("A", "Applications", "applications"),
        ("S", "System", "system"),
        ("N", "Network", "network"),
        ("T", "Terminal", "terminal"),
        ("P", "Plugins", "plugins"),
        ("G", "Settings", "settings"),
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.collapsed = False
        self.buttons: dict[str, QPushButton] = {}
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)
        self._nav_meta: dict[str, tuple[str, str]] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        self.setFixedWidth(206)
        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(12, 14, 12, 12)
        self.root_layout.setSpacing(5)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(8)
        self.logo = GlyphBadge("S", "blue")
        self.logo.setObjectName("brandMark")
        self.brand_copy = QWidget()
        brand_copy_layout = QVBoxLayout(self.brand_copy)
        brand_copy_layout.setContentsMargins(0, 0, 0, 0)
        brand_copy_layout.setSpacing(0)
        self.brand_name = QLabel("SENTINEL AI")
        self.brand_name.setObjectName("sidebarBrandName")
        self.brand_subtitle = QLabel("AI Operating System Assistant")
        self.brand_subtitle.setObjectName("sidebarBrandSubtitle")
        brand_copy_layout.addWidget(self.brand_name)
        brand_copy_layout.addWidget(self.brand_subtitle)

        self.collapse_button = QPushButton("<")
        self.collapse_button.setObjectName("sidebarCollapseButton")
        self.collapse_button.setToolTip("Collapse sidebar")
        self.collapse_button.clicked.connect(self.toggle_collapsed)
        brand_row.addWidget(self.logo)
        brand_row.addWidget(self.brand_copy, 1)
        brand_row.addWidget(self.collapse_button)
        self.root_layout.addLayout(brand_row)
        self.root_layout.addSpacing(18)

        for glyph, label, page_name in self.NAVIGATION_ITEMS:
            button = QPushButton()
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, name=page_name: self.page_selected.emit(name)
            )
            self.button_group.addButton(button)
            self.buttons[page_name] = button
            self._nav_meta[page_name] = (glyph, label)
            self.root_layout.addWidget(button)

        self.root_layout.addItem(
            QSpacerItem(10, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        )

        self.profile_button = QPushButton()
        self.profile_button.setObjectName("profileButton")
        self.profile_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.profile_button.setToolTip("Open Sentinel settings")
        self.profile_button.clicked.connect(self.profile_requested.emit)
        self.root_layout.addWidget(self.profile_button)

        self._apply_labels()
        self.buttons["assistant"].setChecked(True)

    def toggle_collapsed(self) -> None:
        self.set_collapsed(not self.collapsed)

    def set_collapsed(self, collapsed: bool) -> None:
        self.collapsed = collapsed
        self.setFixedWidth(64 if collapsed else 206)
        self.brand_copy.setVisible(not collapsed)
        self.collapse_button.setText(">" if collapsed else "<")
        self.collapse_button.setToolTip(
            "Expand sidebar" if collapsed else "Collapse sidebar"
        )
        self._apply_labels()
        self.collapsed_changed.emit(collapsed)

    def _apply_labels(self) -> None:
        for page_name, button in self.buttons.items():
            glyph, label = self._nav_meta[page_name]
            button.setText(glyph if self.collapsed else f"{glyph}   {label}")
            button.setToolTip(label)

        self.profile_button.setText("S" if self.collapsed else "S   Sarthak")

    def select_page(self, page_name: str) -> None:
        button = self.buttons.get(page_name)
        if button is not None:
            button.setChecked(True)
