"""System overview styled as Sentinel's operational dashboard."""

from __future__ import annotations

import platform
import time
from pathlib import Path

import psutil
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from backend.services.system_monitor import SystemMonitor
from frontend.components.sentinel_ui import MetricRing, SurfaceCard


class SystemPage(QWidget):
    """Present core hardware details and live utilization in one screen."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("contentPage")
        self._build_ui()
        self._load_system_info()
        self._start_refresh_timer()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(12)

        title = QLabel("System")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Live performance and hardware information for this device.")
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        metrics = SurfaceCard()
        metrics.content_layout.addWidget(self._section_label("Overview"))
        metric_row = QHBoxLayout()
        metric_row.setSpacing(10)
        self.rings = {
            "cpu": MetricRing("CPU", "#2d7cf6"),
            "memory": MetricRing("Memory", "#39c784"),
            "disk": MetricRing("Disk", "#f4a641"),
            "battery": MetricRing("Battery", "#9a78f8"),
        }
        for ring in self.rings.values():
            metric_row.addWidget(ring, 1)
        metrics.content_layout.addLayout(metric_row)
        layout.addWidget(metrics)

        details = SurfaceCard()
        details.content_layout.addWidget(self._section_label("System Information"))
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Property", "Value"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        details.content_layout.addWidget(self.table)
        layout.addWidget(details, 1)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def _start_refresh_timer(self) -> None:
        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self._refresh_metrics)
        self.timer.start()
        QTimer.singleShot(0, self._refresh_metrics)

    def _refresh_metrics(self) -> None:
        try:
            snapshot = SystemMonitor.get_snapshot()
        except Exception:
            return

        battery = snapshot.get("battery") or {}
        values = {
            "cpu": (snapshot.get("cpu"), "usage"),
            "memory": (snapshot.get("memory"), "in use"),
            "disk": (snapshot.get("disk"), "used"),
            "battery": (
                battery.get("percent") if battery.get("available") else None,
                "charging" if battery.get("plugged_in") else "battery",
            ),
        }
        for name, (value, detail) in values.items():
            self.rings[name].set_metric(value, detail if value is not None else "unavailable")

    def _load_system_info(self) -> None:
        memory = psutil.virtual_memory()
        disk_root = Path.cwd().anchor or "/"
        disk = psutil.disk_usage(disk_root)
        rows = [
            ("Computer name", platform.node()),
            ("Operating system", platform.platform()),
            ("Processor", platform.processor() or "Unknown"),
            ("CPU cores", str(psutil.cpu_count(logical=False) or "Unknown")),
            ("Logical processors", str(psutil.cpu_count(logical=True) or "Unknown")),
            ("Memory total", self._format_bytes(memory.total)),
            ("Disk total", self._format_bytes(disk.total)),
            ("Uptime", self._uptime_text()),
        ]
        self.table.setRowCount(len(rows))
        for row, (name, value) in enumerate(rows):
            self.table.setItem(row, 0, QTableWidgetItem(name))
            self.table.setItem(row, 1, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()

    @staticmethod
    def _format_bytes(value: int) -> str:
        amount = float(value)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if amount < 1024 or unit == "TB":
                return f"{amount:.1f} {unit}"
            amount /= 1024
        return str(value)

    @staticmethod
    def _uptime_text() -> str:
        seconds = int(time.time() - psutil.boot_time())
        hours, remainder = divmod(seconds, 3600)
        minutes = remainder // 60
        return f"{hours}h {minutes}m"
