"""Sentinel Home dashboard and compact natural-language command center."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from backend.services.assistant_engine import AssistantPlan, AssistantEngine
from backend.services.system_monitor import SystemMonitor
from backend.services.voice_typing import VoiceTyping
from frontend.components.sentinel_ui import ActionTile, GlyphBadge, MetricRing, SurfaceCard


class AssistantPage(QWidget):
    """The dashboard shown when Sentinel starts."""

    command_planned = Signal(object)
    request_page = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sentinelPage")
        self.current_plan: AssistantPlan | None = None
        self.activity: list[tuple[str, str, str, str]] = [
            ("V", "Opened VS Code", "2 min ago", "blue"),
            ("P", "Created Project Inventory Management", "1 hour ago", "violet"),
            ("I", "Installed Python", "3 hours ago", "green"),
            ("S", "Scanned system", "5 hours ago", "orange"),
        ]
        self._build_ui()
        self._start_refresh_timer()

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("dashboardScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setObjectName("dashboardContent")
        self.scroll.setWidget(content)
        root_layout.addWidget(self.scroll)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)

        layout.addLayout(self._build_greeting())
        layout.addLayout(self._build_action_row())
        layout.addLayout(self._build_overview_row())
        layout.addWidget(self._build_command_center())
        layout.addStretch()

    def _build_greeting(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        copy = QVBoxLayout()
        copy.setSpacing(4)

        self.greeting_label = QLabel(self._greeting())
        self.greeting_label.setObjectName("assistantHeroTitle")
        subtitle = QLabel("How can I help you today?")
        subtitle.setObjectName("heroSubtitle")
        copy.addWidget(self.greeting_label)
        copy.addWidget(subtitle)

        layout.addLayout(copy)
        layout.addStretch()
        return layout

    def _build_action_row(self) -> QGridLayout:
        actions = QGridLayout()
        actions.setHorizontalSpacing(10)
        actions.setVerticalSpacing(10)

        tiles = [
            (
                "P",
                "Create Project",
                "Start a new project",
                "violet",
                self._prepare_project_command,
            ),
            (
                "A",
                "Open Application",
                "Launch an application",
                "blue",
                lambda: self.plan_command("open vs code"),
            ),
            (
                "H",
                "System Health",
                "Check system status",
                "green",
                lambda: self.plan_command("system summary"),
            ),
            (
                "F",
                "Search Files",
                "Find files and folders",
                "blue",
                lambda: self.request_page.emit("files"),
            ),
        ]

        for column, (glyph, title, subtitle, accent, callback) in enumerate(tiles):
            tile = ActionTile(glyph, title, subtitle, accent)
            tile.clicked.connect(callback)
            actions.addWidget(tile, 0, column)
            actions.setColumnStretch(column, 1)

        return actions

    def _build_overview_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)

        overview = SurfaceCard()
        overview.setMinimumHeight(190)
        overview.content_layout.addWidget(self._section_title("System Overview"))

        rings = QHBoxLayout()
        rings.setContentsMargins(0, 4, 0, 0)
        rings.setSpacing(8)
        self.metric_rings = {
            "cpu": MetricRing("CPU", "#2d7cf6"),
            "memory": MetricRing("RAM", "#38c686"),
            "disk": MetricRing("Disk", "#f4a641"),
            "battery": MetricRing("Battery", "#9a78f8"),
        }
        for ring in self.metric_rings.values():
            rings.addWidget(ring, 1)
        overview.content_layout.addLayout(rings)

        tasks = SurfaceCard()
        tasks.setMinimumWidth(280)
        tasks.setMinimumHeight(190)
        title_row = QHBoxLayout()
        title_row.addWidget(self._section_title("Recent Tasks"))
        title_row.addStretch()
        clear_button = QPushButton("x")
        clear_button.setObjectName("subtleButton")
        clear_button.setToolTip("Clear displayed activity")
        clear_button.clicked.connect(self._clear_activity)
        title_row.addWidget(clear_button)
        tasks.content_layout.addLayout(title_row)

        self.activity_layout = QVBoxLayout()
        self.activity_layout.setSpacing(8)
        tasks.content_layout.addLayout(self.activity_layout)
        self._render_activity()

        row.addWidget(overview, 3)
        row.addWidget(tasks, 2)
        return row

    def _build_command_center(self) -> SurfaceCard:
        self.command_card = SurfaceCard()
        self.command_card.setObjectName("commandCenter")
        self.command_card.content_layout.setContentsMargins(14, 12, 14, 12)
        self.command_card.content_layout.setSpacing(9)

        command_row = QHBoxLayout()
        command_row.setSpacing(8)
        self.command_input = QLineEdit()
        self.command_input.setObjectName("assistantCommandInput")
        self.command_input.setPlaceholderText("What would you like Sentinel to do?")
        self.command_input.returnPressed.connect(self._plan_current_command)

        voice_button = QPushButton("V")
        voice_button.setObjectName("commandToolButton")
        voice_button.setToolTip("Start Windows voice typing")
        voice_button.clicked.connect(self._start_voice_typing)

        plan_button = QPushButton(">")
        plan_button.setObjectName("assistantSendButton")
        plan_button.setToolTip("Prepare execution plan")
        plan_button.clicked.connect(self._plan_current_command)

        command_row.addWidget(self.command_input, 1)
        command_row.addWidget(voice_button)
        command_row.addWidget(plan_button)

        self.plan_row = QHBoxLayout()
        self.plan_summary = QLabel()
        self.plan_summary.setObjectName("planSummary")
        self.plan_summary.setWordWrap(True)
        self.execute_button = QPushButton("Run plan")
        self.execute_button.setObjectName("executePlanButton")
        self.execute_button.clicked.connect(self._execute_current_plan)
        self.plan_row.addWidget(self.plan_summary, 1)
        self.plan_row.addWidget(self.execute_button)

        self.execution_output = QTextEdit()
        self.execution_output.setObjectName("assistantOutput")
        self.execution_output.setReadOnly(True)
        self.execution_output.setMaximumHeight(92)

        self.command_card.content_layout.addLayout(command_row)
        self.command_card.content_layout.addLayout(self.plan_row)
        self.command_card.content_layout.addWidget(self.execution_output)
        self._set_plan_visible(False)
        return self.command_card

    @staticmethod
    def _section_title(title: str) -> QLabel:
        label = QLabel(title)
        label.setObjectName("sectionTitle")
        return label

    def _start_refresh_timer(self) -> None:
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(5000)
        self.refresh_timer.timeout.connect(self._refresh_system_metrics)
        self.refresh_timer.start()
        QTimer.singleShot(0, self._refresh_system_metrics)

    def _refresh_system_metrics(self) -> None:
        try:
            snapshot = SystemMonitor.get_snapshot()
        except Exception as error:
            self._show_transient_message(f"Could not refresh system metrics: {error}")
            return

        battery = snapshot.get("battery") or {}
        metric_values = {
            "cpu": (snapshot.get("cpu"), "usage"),
            "memory": (snapshot.get("memory"), "in use"),
            "disk": (snapshot.get("disk"), "used"),
            "battery": (
                battery.get("percent") if battery.get("available") else None,
                "charging" if battery.get("plugged_in") else "battery",
            ),
        }
        for name, (value, detail) in metric_values.items():
            ring = self.metric_rings[name]
            ring.set_metric(value, detail if value is not None else "unavailable")

    def plan_command(self, command: str) -> None:
        self.command_input.setText(command)
        self._plan_current_command()

    def start_new_command(self) -> None:
        self.current_plan = None
        self.command_input.clear()
        self.execution_output.clear()
        self._set_plan_visible(False)
        self.command_input.setFocus()

    def set_refresh_interval(self, seconds: int) -> None:
        self.refresh_timer.setInterval(max(3, min(int(seconds), 60)) * 1000)

    def shutdown_worker(self) -> None:
        self.refresh_timer.stop()

    def _prepare_project_command(self) -> None:
        self.start_new_command()
        self.command_input.setPlaceholderText(
            "Create a project folder in D drive named..."
        )
        self.command_input.setFocus()

    def _plan_current_command(self) -> None:
        command = self.command_input.text().strip()
        if not command:
            self._show_transient_message("Describe a task before preparing a plan.")
            return

        self.current_plan = AssistantEngine.plan(command)
        self.command_planned.emit(self.current_plan)
        lines = [self.current_plan.summary]
        lines.extend(
            f"{index + 1}. {action.description}"
            for index, action in enumerate(self.current_plan.actions)
        )
        lines.extend(f"Note: {warning}" for warning in self.current_plan.warnings)
        self.execution_output.setPlainText("\n".join(lines))
        self.plan_summary.setText(
            "Plan ready. Review the steps, then run it."
            if self.current_plan.can_execute
            else "Sentinel needs a safer or more specific command."
        )
        self.execute_button.setEnabled(self.current_plan.can_execute)
        self._set_plan_visible(True)

    def _execute_current_plan(self) -> None:
        if self.current_plan is None or not self.current_plan.can_execute:
            return

        protected_actions = [
            action
            for action in self.current_plan.actions
            if action.requires_confirmation
        ]
        if protected_actions:
            details = "\n".join(
                f"- {action.description}" for action in protected_actions
            )
            response = QMessageBox.question(
                self,
                "Confirm Sentinel Action",
                "Sentinel is ready to make these changes:\n\n"
                f"{details}\n\nContinue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if response != QMessageBox.StandardButton.Yes:
                self.plan_summary.setText("Action cancelled. Nothing was changed.")
                return

        results = AssistantEngine.execute(self.current_plan)
        succeeded = sum(bool(result.get("success")) for result in results)
        output: list[str] = []
        for result in results:
            prefix = "Done" if result.get("success") else "Could not complete"
            output.append(f"{prefix}: {result.get('message', 'No result message.')}")
            if result.get("details"):
                output.append(str(result["details"]))

        self.execution_output.setPlainText("\n".join(output))
        self.plan_summary.setText(
            f"Completed {succeeded} of {len(results)} planned actions."
        )
        self.execute_button.setEnabled(False)
        self._add_activity("T", self.current_plan.summary, "just now", "green")

    def _start_voice_typing(self) -> None:
        self.command_input.setFocus()
        QTimer.singleShot(100, self._launch_voice_typing)

    def _launch_voice_typing(self) -> None:
        result = VoiceTyping.start()
        self._show_transient_message(str(result["message"]))

    def _set_plan_visible(self, visible: bool) -> None:
        self.plan_summary.setVisible(visible)
        self.execute_button.setVisible(visible)
        self.execution_output.setVisible(visible)

    def _show_transient_message(self, message: str) -> None:
        self.plan_summary.setText(message)
        self.execute_button.setEnabled(False)
        self._set_plan_visible(True)

    def _add_activity(self, glyph: str, title: str, when: str, accent: str) -> None:
        self.activity.insert(0, (glyph, title, when, accent))
        self.activity = self.activity[:4]
        self._render_activity()

    def _clear_activity(self) -> None:
        self.activity.clear()
        self._render_activity()

    def _render_activity(self) -> None:
        self._clear_layout(self.activity_layout)
        if not self.activity:
            empty = QLabel("No tasks in this session yet.")
            empty.setObjectName("cardSubtitle")
            self.activity_layout.addWidget(empty)
            return

        for glyph, title, when, accent in self.activity:
            row = QHBoxLayout()
            row.setSpacing(8)
            row.addWidget(GlyphBadge(glyph, accent))
            title_label = QLabel(title)
            title_label.setObjectName("activityText")
            title_label.setWordWrap(True)
            time_label = QLabel(when)
            time_label.setObjectName("activityTime")
            row.addWidget(title_label, 1)
            row.addWidget(time_label)
            self.activity_layout.addLayout(row)

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
            elif item.layout() is not None:
                AssistantPage._clear_layout(item.layout())

    @staticmethod
    def _greeting() -> str:
        hour = datetime.now().hour
        if hour < 12:
            phrase = "Good morning"
        elif hour < 18:
            phrase = "Good afternoon"
        else:
            phrase = "Good evening"
        return f"{phrase}, Sarthak!"
