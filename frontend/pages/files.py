"""Sentinel-styled file explorer surface."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from backend.services.file_manager import FileManager
from frontend.components.sentinel_ui import SurfaceCard


class FilesPage(QWidget):
    """Browse and search the local file system through a compact explorer UI."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("contentPage")
        self.current_path = Path.home()
        self._build_ui()
        self._load_directory()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(12)

        header = QHBoxLayout()
        copy = QVBoxLayout()
        copy.setSpacing(3)
        title = QLabel("Files")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Browse, search, and inspect your local workspace.")
        subtitle.setObjectName("pageSubtitle")
        copy.addWidget(title)
        copy.addWidget(subtitle)
        header.addLayout(copy)
        header.addStretch()
        layout.addLayout(header)

        toolbar = SurfaceCard()
        toolbar.content_layout.setContentsMargins(12, 10, 12, 10)
        path_row = QHBoxLayout()
        path_row.setSpacing(7)

        up_button = QPushButton("Up")
        up_button.setObjectName("secondaryButton")
        up_button.clicked.connect(self._go_up)

        self.path_input = QLineEdit(str(self.current_path))
        self.path_input.setPlaceholderText("Enter a folder path...")
        self.path_input.returnPressed.connect(self._load_directory_from_input)

        open_button = QPushButton("Open")
        open_button.setObjectName("primaryButton")
        open_button.clicked.connect(self._load_directory_from_input)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search this folder...")
        self.search_input.setMaximumWidth(230)
        self.search_input.returnPressed.connect(self._search)

        path_row.addWidget(up_button)
        path_row.addWidget(self.path_input, 1)
        path_row.addWidget(open_button)
        path_row.addWidget(self.search_input)
        toolbar.content_layout.addLayout(path_row)
        layout.addWidget(toolbar)

        explorer = SurfaceCard()
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Name", "Date modified", "Type", "Size"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.verticalHeader().setVisible(False)
        self.table.cellDoubleClicked.connect(self._open_selected_folder)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        explorer.content_layout.addWidget(self.table)

        self.status_label = QLabel("Ready.")
        self.status_label.setObjectName("mutedLabel")
        explorer.content_layout.addWidget(self.status_label)
        layout.addWidget(explorer, 1)

    def _load_directory_from_input(self) -> None:
        self.current_path = Path(self.path_input.text()).expanduser()
        self._load_directory()

    def _load_directory(self) -> None:
        try:
            entries = FileManager.list_directory(self.current_path)
        except Exception as error:
            self.status_label.setText(f"Could not open this location: {error}")
            return

        self.path_input.setText(str(self.current_path.resolve()))
        self.search_input.clear()
        self._populate(entries)
        self.status_label.setText(f"{len(entries)} items in this folder.")

    def _search(self) -> None:
        try:
            entries = FileManager.search(self.current_path, self.search_input.text())
        except Exception as error:
            self.status_label.setText(f"Could not search this location: {error}")
            return

        self._populate(entries)
        self.status_label.setText(f"{len(entries)} matching items.")

    def _go_up(self) -> None:
        self.current_path = self.current_path.expanduser().resolve().parent
        self._load_directory()

    def _open_selected_folder(self, row: int, column: int) -> None:
        del column
        name_item = self.table.item(row, 0)
        type_item = self.table.item(row, 2)
        if name_item is None or type_item is None or type_item.text() != "Folder":
            return
        self.current_path = Path(str(name_item.data(Qt.ItemDataRole.UserRole)))
        self._load_directory()

    def _populate(self, entries: list[dict[str, object]]) -> None:
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            is_dir = bool(entry.get("is_dir"))
            modified = datetime.fromtimestamp(float(entry.get("modified") or 0))
            size = entry.get("size")
            values = [
                str(entry.get("name") or ""),
                modified.strftime("%d-%m-%Y %I:%M %p"),
                "Folder" if is_dir else "File",
                "-" if size is None else self._format_size(int(size)),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in {2, 3}:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if column == 0:
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        str(entry.get("path") or ""),
                    )
                self.table.setItem(row, column, item)

        self.table.resizeColumnsToContents()

    @staticmethod
    def _format_size(size: int) -> str:
        units = ("B", "KB", "MB", "GB", "TB")
        value = float(size)
        for unit in units:
            if value < 1024 or unit == units[-1]:
                return f"{value:.1f} {unit}"
            value /= 1024
        return f"{size} B"
