"""Visual local plugin inventory for Sentinel."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from frontend.components.sentinel_ui import AppTile, SurfaceCard


class PluginsPage(QWidget):
    """Show locally available Sentinel plugins in a compact card grid."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("contentPage")
        self.plugins_path = Path("plugins")
        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(12)

        header = QHBoxLayout()
        copy = QVBoxLayout()
        copy.setSpacing(3)
        title = QLabel("Plugins")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Tools and integrations available to this Sentinel workspace.")
        subtitle.setObjectName("pageSubtitle")
        copy.addWidget(title)
        copy.addWidget(subtitle)
        header.addLayout(copy)
        header.addStretch()
        refresh = QPushButton("Refresh")
        refresh.setObjectName("secondaryButton")
        refresh.clicked.connect(self._refresh)
        header.addWidget(refresh)
        layout.addLayout(header)

        card = SurfaceCard()
        card.content_layout.addWidget(self._section_label("Installed Plugins"))
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(10)
        self.grid.setVerticalSpacing(10)
        card.content_layout.addLayout(self.grid)
        card.content_layout.addStretch()

        self.status_label = QLabel("Loading plugins...")
        self.status_label.setObjectName("mutedLabel")
        card.content_layout.addWidget(self.status_label)
        layout.addWidget(card, 1)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def _refresh(self) -> None:
        self._clear_grid()
        if not self.plugins_path.exists():
            self.status_label.setText("No local plugins directory is available yet.")
            return

        plugins = [item for item in self.plugins_path.iterdir() if item.is_dir()]
        for index, plugin in enumerate(plugins):
            tile = AppTile(plugin.name[:1].upper(), plugin.name, "Installed", "green")
            tile.clicked.connect(
                lambda selected=plugin: self._select_plugin(selected)
            )
            self.grid.addWidget(tile, index // 4, index % 4)
            self.grid.setColumnStretch(index % 4, 1)

        self.status_label.setText(f"{len(plugins)} plugin directories found.")

    def _select_plugin(self, plugin: Path) -> None:
        self.status_label.setText(f"Selected plugin: {plugin.name}")

    def _clear_grid(self) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
