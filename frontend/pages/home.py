"""Dashboard page with live system statistics and performance charts."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from backend.services.system_monitor import SystemMonitor
from frontend.components.status_card import StatusCard
from frontend.components.system_chart import SystemChart


class HomePage(QWidget):
    """Show current system health and recent usage history."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.setObjectName("homePage")

        self._build_ui()
        self._start_monitoring()

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(26, 24, 26, 24)
        main_layout.setSpacing(18)

        title_label = QLabel("System Performance Dashboard")
        title_label.setObjectName("pageTitle")

        subtitle_label = QLabel(
            "Live CPU, memory, disk, and battery telemetry from this machine."
        )
        subtitle_label.setObjectName("pageSubtitle")
        subtitle_label.setWordWrap(True)

        main_layout.addWidget(title_label)
        main_layout.addWidget(subtitle_label)

        cards_layout = QGridLayout()
        cards_layout.setHorizontalSpacing(16)
        cards_layout.setVerticalSpacing(16)

        self.cpu_card = StatusCard("CPU Usage", color="#4f8cff")
        self.memory_card = StatusCard("Memory Usage", color="#49c46d")
        self.disk_card = StatusCard("Disk Usage", color="#f5a742")
        self.battery_card = StatusCard("Battery", color="#d9578b")

        cards = [
            self.cpu_card,
            self.memory_card,
            self.disk_card,
            self.battery_card,
        ]

        for column, card in enumerate(cards):
            cards_layout.addWidget(card, 0, column)
            cards_layout.setColumnStretch(column, 1)

        main_layout.addLayout(cards_layout)

        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(16)

        self.cpu_chart = SystemChart("CPU Usage Over Time", "CPU %")
        self.memory_chart = SystemChart("Memory Usage Over Time", "Memory %")

        charts_layout.addWidget(self.cpu_chart, 1)
        charts_layout.addWidget(self.memory_chart, 1)

        main_layout.addLayout(charts_layout, 1)

        self.status_label = QLabel("Waiting for the first system snapshot.")
        self.status_label.setObjectName("mutedLabel")
        self.status_label.setWordWrap(True)
        main_layout.addWidget(self.status_label)

    def _start_monitoring(self) -> None:
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(3000)
        self.refresh_timer.timeout.connect(self._refresh_system_data)
        self.refresh_timer.start()

        QTimer.singleShot(0, self._refresh_system_data)

    def _refresh_system_data(self) -> None:
        try:
            snapshot = SystemMonitor.get_snapshot()
        except Exception as error:
            self.status_label.setText(f"System monitor error: {error}")
            return

        cpu = self._safe_float(snapshot.get("cpu"))
        memory = self._safe_float(snapshot.get("memory"))
        disk = self._safe_float(snapshot.get("disk"))
        battery = snapshot.get("battery")

        self.cpu_card.set_value(cpu)
        self.memory_card.set_value(memory)
        self.disk_card.set_value(disk)
        self._update_battery_card(battery)

        self.cpu_chart.update_data(cpu)
        self.memory_chart.update_data(memory)

        self.status_label.setText("System telemetry is updating once per second.")

    def _update_battery_card(self, battery: Any) -> None:
        if not isinstance(battery, dict) or not battery.get("available"):
            self.battery_card.set_text("N/A")
            return

        percent = self._safe_float(battery.get("percent"))
        plugged_in = bool(battery.get("plugged_in"))
        state = "Charging" if plugged_in else "On battery"

        self.battery_card.set_value(percent)
        self.battery_card.value_label.setText(f"{percent:.1f}%")
        self.battery_card.progress_bar.setToolTip(state)

    @staticmethod
    def _safe_float(value: object) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0
