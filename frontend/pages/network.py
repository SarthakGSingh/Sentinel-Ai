"""Network overview with compact operational metrics."""

from __future__ import annotations

from PySide6.QtWidgets import QAbstractItemView, QGridLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from backend.services.network_monitor import NetworkMonitor
from frontend.components.sentinel_ui import SurfaceCard


class NetworkPage(QWidget):
    """Display interfaces and traffic counters in Sentinel's dashboard style."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("contentPage")
        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(12)

        header = QHBoxLayout()
        copy = QVBoxLayout()
        copy.setSpacing(3)
        title = QLabel("Network")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Connection status, traffic, and available adapters.")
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

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(10)
        metrics.setVerticalSpacing(10)
        self.metric_labels: dict[str, QLabel] = {}
        self.metric_details: dict[str, QLabel] = {}
        for column, (key, title) in enumerate(
            (("status", "Status"), ("upload", "Upload"), ("download", "Download"), ("adapters", "Adapters"))
        ):
            card = SurfaceCard()
            card.setMinimumHeight(86)
            title_label = QLabel(title)
            title_label.setObjectName("statCaption")
            value_label = QLabel("--")
            value_label.setObjectName("bigStat")
            detail_label = QLabel("Waiting for network data")
            detail_label.setObjectName("cardSubtitle")
            card.content_layout.addWidget(title_label)
            card.content_layout.addWidget(value_label)
            card.content_layout.addWidget(detail_label)
            self.metric_labels[key] = value_label
            self.metric_details[key] = detail_label
            metrics.addWidget(card, 0, column)
            metrics.setColumnStretch(column, 1)
        layout.addLayout(metrics)

        interface_card = SurfaceCard()
        interface_card.content_layout.addWidget(self._section_label("Network Interfaces"))
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Interface", "IPv4", "Status", "Speed", "MTU"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        interface_card.content_layout.addWidget(self.table)

        self.status_label = QLabel("Ready.")
        self.status_label.setObjectName("mutedLabel")
        interface_card.content_layout.addWidget(self.status_label)
        layout.addWidget(interface_card, 1)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def _refresh(self) -> None:
        try:
            snapshot = NetworkMonitor.get_snapshot()
        except Exception as error:
            self.status_label.setText(f"Network error: {error}")
            return

        interfaces = snapshot["interfaces"]
        io = snapshot["io"]
        active = [item for item in interfaces if item["is_up"]]
        self.metric_labels["status"].setText("Connected" if active else "Offline")
        self.metric_labels["upload"].setText(self._format_bytes(io["bytes_sent"]))
        self.metric_labels["download"].setText(self._format_bytes(io["bytes_recv"]))
        self.metric_labels["adapters"].setText(str(len(active)))
        self.metric_details["status"].setText(
            "Internet adapter available" if active else "No active adapter"
        )
        self.metric_details["upload"].setText("Total sent")
        self.metric_details["download"].setText("Total received")
        self.metric_details["adapters"].setText("Connected interfaces")

        self.table.setRowCount(len(interfaces))
        for row, interface in enumerate(interfaces):
            values = [
                interface["name"],
                interface["addresses"],
                "Connected" if interface["is_up"] else "Offline",
                f"{interface['speed']} Mbps",
                str(interface["mtu"]),
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(str(value)))

        self.table.resizeColumnsToContents()
        self.status_label.setText(
            f"{len(active)} active adapters. Traffic totals update on refresh."
        )

    @staticmethod
    def _format_bytes(value: int) -> str:
        amount = float(value)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if amount < 1024 or unit == "TB":
                return f"{amount:.1f} {unit}"
            amount /= 1024
        return str(value)
