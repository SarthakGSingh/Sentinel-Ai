"""Live, read-only inventory of Python packages in Sentinel's environment."""

from __future__ import annotations

from importlib.metadata import distributions

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class PackagesPage(QWidget):
    """Let users inspect installed packages without changing the environment."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.packages: list[dict[str, str]] = []
        self._build_ui()
        self._load_packages()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(14)

        title = QLabel("Packages")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Installed Python packages in Sentinel's active environment.")
        subtitle.setObjectName("pageSubtitle")

        controls = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter packages by name or description...")
        self.search_input.textChanged.connect(self._render_packages)

        refresh_button = QPushButton("Refresh inventory")
        refresh_button.setObjectName("primaryButton")
        refresh_button.clicked.connect(self._load_packages)

        controls.addWidget(self.search_input, 1)
        controls.addWidget(refresh_button)

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Package", "Version", "Summary"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        self.status_label = QLabel("Loading installed packages...")
        self.status_label.setObjectName("mutedLabel")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(controls)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.status_label)

    def _load_packages(self) -> None:
        package_by_name: dict[str, dict[str, str]] = {}

        for distribution in distributions():
            metadata = distribution.metadata
            name = str(metadata.get("Name") or distribution.name or "Unknown")
            package_by_name[name.lower()] = {
                "name": name,
                "version": str(distribution.version or "Unknown"),
                "summary": str(metadata.get("Summary") or "No description"),
            }

        self.packages = sorted(
            package_by_name.values(),
            key=lambda package: package["name"].lower(),
        )
        self._render_packages()

    def _render_packages(self) -> None:
        query = self.search_input.text().strip().lower()
        visible_packages = [
            package
            for package in self.packages
            if query in package["name"].lower()
            or query in package["summary"].lower()
        ]

        self.table.setRowCount(len(visible_packages))
        for row, package in enumerate(visible_packages):
            self.table.setItem(row, 0, QTableWidgetItem(package["name"]))
            self.table.setItem(row, 1, QTableWidgetItem(package["version"]))
            self.table.setItem(row, 2, QTableWidgetItem(package["summary"]))

        self.table.resizeColumnsToContents()
        self.status_label.setText(
            f"Showing {len(visible_packages)} of {len(self.packages)} packages."
        )
