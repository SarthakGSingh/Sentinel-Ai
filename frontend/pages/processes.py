from __future__ import annotations

import os
import sys
from typing import Any

from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QCloseEvent, QHideEvent, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from backend.workers.process_worker import ProcessWorker


class NumericTableWidgetItem(QTableWidgetItem):
    """Table item that sorts numbers numerically instead of alphabetically."""

    def __init__(self, text: str, numeric_value: float) -> None:
        super().__init__(text)
        self.numeric_value = numeric_value

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, NumericTableWidgetItem):
            return self.numeric_value < other.numeric_value

        try:
            return self.numeric_value < float(
                other.text().replace("%", "").strip()
            )
        except (TypeError, ValueError):
            return super().__lt__(other)


class ProcessesPage(QWidget):
    """Display and safely manage running system processes."""

    PROCESS_DATA_ROLE = Qt.ItemDataRole.UserRole

    refresh_requested = Signal()
    termination_requested = Signal(int, str, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.all_processes: list[dict[str, Any]] = []
        self.selected_process: dict[str, Any] | None = None
        self.selection_to_restore: tuple[int, float] | None = None

        self.refresh_in_progress = False
        self.termination_in_progress = False
        self.worker_shutdown_complete = False

        self._build_ui()
        self._setup_worker()
        self._connect_signals()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(20000)
        self.refresh_timer.timeout.connect(
            self.request_process_refresh
        )

    def _build_ui(self) -> None:
        """Create the process manager user interface."""

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(16)

        title_label = QLabel("Process Manager")
        title_label.setObjectName("pageTitle")
        title_label.setStyleSheet(
            """
            QLabel {
                color: #f4f7ff;
                font-size: 26px;
                font-weight: 700;
            }
            """
        )

        description_label = QLabel(
            "Inspect running processes and safely terminate selected "
            "user applications."
        )
        description_label.setWordWrap(True)
        description_label.setStyleSheet(
            """
            QLabel {
                color: #9aa6bd;
                font-size: 13px;
            }
            """
        )

        main_layout.addWidget(title_label)
        main_layout.addWidget(description_label)

        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search by process name, PID, or status..."
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumHeight(38)
        self.search_input.setStyleSheet(
            """
            QLineEdit {
                background-color: #151b2b;
                color: #f4f7ff;
                border: 1px solid #2a3550;
                border-radius: 8px;
                padding: 7px 12px;
            }

            QLineEdit:focus {
                border: 1px solid #557cff;
            }
            """
        )

        self.process_count_label = QLabel("0 processes")
        self.process_count_label.setMinimumWidth(110)
        self.process_count_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.process_count_label.setStyleSheet(
            """
            QLabel {
                color: #aab5ca;
                background-color: #151b2b;
                border: 1px solid #2a3550;
                border-radius: 8px;
                padding: 8px 12px;
            }
            """
        )

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setMinimumHeight(38)
        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.refresh_button.setStyleSheet(
            """
            QPushButton {
                background-color: #3458d4;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #466ce8;
            }

            QPushButton:pressed {
                background-color: #294ab7;
            }

            QPushButton:disabled {
                background-color: #29334a;
                color: #768198;
            }
            """
        )

        controls_layout.addWidget(self.search_input, 1)
        controls_layout.addWidget(self.process_count_label)
        controls_layout.addWidget(self.refresh_button)

        main_layout.addLayout(controls_layout)

        self.process_table = QTableWidget()
        self.process_table.setColumnCount(5)
        self.process_table.setHorizontalHeaderLabels(
            [
                "Process Name",
                "PID",
                "Status",
                "CPU",
                "Memory",
            ]
        )

        self.process_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.process_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.process_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.process_table.setAlternatingRowColors(True)
        self.process_table.setSortingEnabled(True)
        self.process_table.verticalHeader().setVisible(False)
        self.process_table.setShowGrid(False)

        table_header = self.process_table.horizontalHeader()
        table_header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )
        table_header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        table_header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        table_header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        table_header.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        self.process_table.setStyleSheet(
            """
            QTableWidget {
                background-color: #111727;
                alternate-background-color: #151c2e;
                color: #e8edfa;
                border: 1px solid #273149;
                border-radius: 10px;
                selection-background-color: #304fba;
                selection-color: white;
            }

            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #202a40;
            }

            QHeaderView::section {
                background-color: #1b2438;
                color: #c6d0e5;
                border: none;
                border-right: 1px solid #2a3550;
                padding: 10px;
                font-weight: 600;
            }
            """
        )

        main_layout.addWidget(self.process_table, 1)

        details_frame = QFrame()
        details_frame.setStyleSheet(
            """
            QFrame {
                background-color: #141b2c;
                border: 1px solid #28334d;
                border-radius: 10px;
            }

            QLabel {
                border: none;
                background: transparent;
            }
            """
        )

        details_layout = QVBoxLayout(details_frame)
        details_layout.setContentsMargins(16, 14, 16, 14)
        details_layout.setSpacing(10)

        details_header_layout = QHBoxLayout()

        details_title = QLabel("Selected Process")
        details_title.setStyleSheet(
            """
            QLabel {
                color: #f4f7ff;
                font-size: 15px;
                font-weight: 700;
            }
            """
        )

        self.terminate_button = QPushButton("Terminate Process")
        self.terminate_button.setEnabled(False)
        self.terminate_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.terminate_button.setStyleSheet(
            """
            QPushButton {
                background-color: #bd3f52;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 8px 16px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #d34d61;
            }

            QPushButton:pressed {
                background-color: #a83245;
            }

            QPushButton:disabled {
                background-color: #333b4c;
                color: #778196;
            }
            """
        )

        details_header_layout.addWidget(details_title)
        details_header_layout.addStretch()
        details_header_layout.addWidget(self.terminate_button)

        self.process_details_label = QLabel(
            "Select a process to view its details."
        )
        self.process_details_label.setWordWrap(True)
        self.process_details_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.process_details_label.setStyleSheet(
            """
            QLabel {
                color: #aeb9ce;
                font-size: 13px;
            }
            """
        )

        self.action_status_label = QLabel(
            "Process information will refresh automatically."
        )
        self.action_status_label.setWordWrap(True)
        self.action_status_label.setStyleSheet(
            """
            QLabel {
                color: #8390a8;
                font-size: 12px;
            }
            """
        )

        details_layout.addLayout(details_header_layout)
        details_layout.addWidget(self.process_details_label)
        details_layout.addWidget(self.action_status_label)

        main_layout.addWidget(details_frame)

    def _setup_worker(self) -> None:
        """Create and start the persistent process worker thread."""

        self.process_thread = QThread(self)
        self.process_worker = ProcessWorker()

        self.process_worker.moveToThread(self.process_thread)

        self.refresh_requested.connect(
            self.process_worker.collect_processes
        )
        self.termination_requested.connect(
            self.process_worker.terminate_process
        )

        self.process_worker.processes_ready.connect(
            self._on_processes_ready
        )
        self.process_worker.termination_finished.connect(
            self._on_termination_finished
        )
        self.process_worker.error_occurred.connect(
            self._on_worker_error
        )

        self.process_thread.finished.connect(
            self.process_worker.deleteLater
        )

        self.process_thread.start()

        app = QApplication.instance()

        if app is not None:
            app.aboutToQuit.connect(self.shutdown_worker)

    def _connect_signals(self) -> None:
        """Connect UI events to page methods."""

        self.search_input.textChanged.connect(
            self._apply_process_filter
        )
        self.refresh_button.clicked.connect(
            self.request_process_refresh
        )
        self.process_table.itemSelectionChanged.connect(
            self._on_process_selected
        )
        self.terminate_button.clicked.connect(
            self.confirm_process_termination
        )

    def request_process_refresh(self) -> None:
        """Request a process scan without blocking the GUI thread."""

        if self.worker_shutdown_complete:
            return

        if not self.process_thread.isRunning():
            return

        if self.refresh_in_progress:
            return

        if self.termination_in_progress:
            return

        self._remember_current_selection()

        self.refresh_in_progress = True
        self.refresh_button.setEnabled(False)

        self.action_status_label.setText(
            "Refreshing process information..."
        )
        self.action_status_label.setStyleSheet(
            "color: #8390a8;"
        )

        self.refresh_requested.emit()

    def _on_processes_ready(
        self,
        processes: object,
    ) -> None:
        """Receive process information from the worker."""

        self.refresh_in_progress = False
        self.refresh_button.setEnabled(
            not self.termination_in_progress
        )

        if not isinstance(processes, list):
            self._show_process_error(
                "The worker returned invalid process information."
            )
            return

        valid_processes: list[dict[str, Any]] = []

        for process in processes:
            if isinstance(process, dict):
                valid_processes.append(process)

        self.all_processes = valid_processes
        self._apply_process_filter()

        self.action_status_label.setText(
            "Process information updated."
        )
        self.action_status_label.setStyleSheet(
            "color: #52d273;"
        )

    def _apply_process_filter(self) -> None:
        """Filter the process list using the search field."""

        query = self.search_input.text().strip().lower()

        if not query:
            visible_processes = self.all_processes
        else:
            visible_processes = []

            for process in self.all_processes:
                name = str(process.get("name", "")).lower()
                pid = str(process.get("pid", "")).lower()
                status = str(process.get("status", "")).lower()

                if (
                    query in name
                    or query in pid
                    or query in status
                ):
                    visible_processes.append(process)

        self._populate_process_table(visible_processes)

    def _populate_process_table(
        self,
        processes: list[dict[str, Any]],
    ) -> None:
        """Populate the table while preserving responsiveness."""

        sorting_was_enabled = self.process_table.isSortingEnabled()

        self.process_table.setSortingEnabled(False)
        self.process_table.setUpdatesEnabled(False)
        self.process_table.blockSignals(True)

        try:
            self.process_table.clearContents()
            self.process_table.setRowCount(len(processes))

            for row, process in enumerate(processes):
                pid = self._safe_int(process.get("pid"))
                name = str(
                    process.get("name") or "Unknown"
                )
                status = str(
                    process.get("status") or "unknown"
                )
                cpu_percent = self._safe_float(
                    process.get(
                        "cpu_percent",
                        process.get("cpu", 0.0),
                    )
                )
                memory_percent = self._safe_float(
                    process.get(
                        "memory_percent",
                        process.get("memory", 0.0),
                    )
                )

                name_item = QTableWidgetItem(name)
                name_item.setData(
                    self.PROCESS_DATA_ROLE,
                    process,
                )

                pid_item = NumericTableWidgetItem(
                    str(pid),
                    float(pid),
                )
                status_item = QTableWidgetItem(status)

                cpu_item = NumericTableWidgetItem(
                    f"{cpu_percent:.1f}%",
                    cpu_percent,
                )
                memory_item = NumericTableWidgetItem(
                    f"{memory_percent:.1f}%",
                    memory_percent,
                )

                pid_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )
                status_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )
                cpu_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )
                memory_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                if self._process_is_protected(process):
                    protected_color = QColor("#737e94")

                    for item in (
                        name_item,
                        pid_item,
                        status_item,
                        cpu_item,
                        memory_item,
                    ):
                        item.setForeground(protected_color)

                    reason = self._protection_reason(process)

                    name_item.setToolTip(
                        f"Protected process: {reason}"
                    )

                self.process_table.setItem(
                    row,
                    0,
                    name_item,
                )
                self.process_table.setItem(
                    row,
                    1,
                    pid_item,
                )
                self.process_table.setItem(
                    row,
                    2,
                    status_item,
                )
                self.process_table.setItem(
                    row,
                    3,
                    cpu_item,
                )
                self.process_table.setItem(
                    row,
                    4,
                    memory_item,
                )

        finally:
            self.process_table.blockSignals(False)
            self.process_table.setUpdatesEnabled(True)
            self.process_table.setSortingEnabled(
                sorting_was_enabled
            )

        count = len(processes)
        suffix = "process" if count == 1 else "processes"
        self.process_count_label.setText(
            f"{count} {suffix}"
        )

        self._restore_previous_selection()

        if self.process_table.currentRow() < 0:
            self.selected_process = None
            self.terminate_button.setEnabled(False)
            self.process_details_label.setText(
                "Select a process to view its details."
            )

    def _on_process_selected(self) -> None:
        """Display details for the selected table row."""

        selected_rows = self.process_table.selectionModel().selectedRows()

        if not selected_rows:
            self.selected_process = None
            self.terminate_button.setEnabled(False)
            self.process_details_label.setText(
                "Select a process to view its details."
            )
            return

        row = selected_rows[0].row()
        name_item = self.process_table.item(row, 0)

        if name_item is None:
            self.selected_process = None
            self.terminate_button.setEnabled(False)
            return

        process = name_item.data(self.PROCESS_DATA_ROLE)

        if not isinstance(process, dict):
            self.selected_process = None
            self.terminate_button.setEnabled(False)
            return

        self.selected_process = process

        pid = self._safe_int(process.get("pid"))
        name = str(process.get("name") or "Unknown")
        status = str(process.get("status") or "unknown")
        cpu_percent = self._safe_float(
            process.get(
                "cpu_percent",
                process.get("cpu", 0.0),
            )
        )
        memory_percent = self._safe_float(
            process.get(
                "memory_percent",
                process.get("memory", 0.0),
            )
        )

        protected = self._process_is_protected(process)

        details = (
            f"Name: {name}    "
            f"PID: {pid}    "
            f"Status: {status}    "
            f"CPU: {cpu_percent:.1f}%    "
            f"Memory: {memory_percent:.1f}%"
        )

        if protected:
            details += (
                "\nTermination disabled: "
                f"{self._protection_reason(process)}"
            )

        self.process_details_label.setText(details)

        self.terminate_button.setEnabled(
            not protected
            and not self.termination_in_progress
            and pid > 0
        )

    def confirm_process_termination(self) -> None:
        """Ask the user to confirm process termination."""

        if self.termination_in_progress:
            return

        if self.selected_process is None:
            QMessageBox.information(
                self,
                "No Process Selected",
                "Select a process before requesting termination.",
            )
            return

        process = self.selected_process
        pid = self._safe_int(process.get("pid"))
        name = str(process.get("name") or "Unknown")
        create_time = self._safe_float(
            process.get("create_time", 0.0)
        )

        if pid <= 0:
            QMessageBox.warning(
                self,
                "Invalid Process",
                "The selected process does not have a valid PID.",
            )
            return

        if self._process_is_protected(process):
            QMessageBox.warning(
                self,
                "Protected Process",
                (
                    "Sentinel AI will not terminate this process.\n\n"
                    f"Reason: {self._protection_reason(process)}"
                ),
            )
            return

        response = QMessageBox.question(
            self,
            "Confirm Process Termination",
            (
                "Are you sure you want to terminate this process?\n\n"
                f"Name: {name}\n"
                f"PID: {pid}\n\n"
                "Unsaved work in the application may be lost."
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if response != QMessageBox.StandardButton.Yes:
            self.action_status_label.setText(
                "Process termination was cancelled."
            )
            self.action_status_label.setStyleSheet(
                "color: #8390a8;"
            )
            return

        self._request_process_termination(
            pid=pid,
            name=name,
            create_time=create_time,
        )

    def _request_process_termination(
        self,
        *,
        pid: int,
        name: str,
        create_time: float,
    ) -> None:
        """Send a termination request to the background worker."""

        if self.worker_shutdown_complete:
            return

        if not self.process_thread.isRunning():
            QMessageBox.warning(
                self,
                "Worker Unavailable",
                "The process worker is not currently running.",
            )
            return

        self.termination_in_progress = True
        self.refresh_timer.stop()

        self.terminate_button.setEnabled(False)
        self.refresh_button.setEnabled(False)

        self.action_status_label.setText(
            f"Requesting termination of {name}..."
        )
        self.action_status_label.setStyleSheet(
            "color: #f5b942;"
        )

        self.termination_requested.emit(
            pid,
            name,
            create_time,
        )

    def _on_termination_finished(
        self,
        result: object,
    ) -> None:
        """Handle a termination result in the GUI thread."""

        self.termination_in_progress = False
        self.selected_process = None
        self.refresh_button.setEnabled(True)
        self.terminate_button.setEnabled(False)

        if not isinstance(result, dict):
            result = {
                "success": False,
                "message": (
                    "The process worker returned an invalid result."
                ),
            }

        success = bool(result.get("success"))

        if success:
            message = str(
                result.get(
                    "message",
                    "The process was terminated.",
                )
            )

            self.action_status_label.setText(message)
            self.action_status_label.setStyleSheet(
                "color: #52d273;"
            )

            QMessageBox.information(
                self,
                "Process Terminated",
                message,
            )
        else:
            message = str(
                result.get(
                    "message",
                    "The termination request failed.",
                )
            )

            self.action_status_label.setText(message)
            self.action_status_label.setStyleSheet(
                "color: #ff6b7a;"
            )

            QMessageBox.warning(
                self,
                "Termination Failed",
                message,
            )

        if self.isVisible():
            self.refresh_timer.start()
            self.request_process_refresh()

    def _on_worker_error(self, error: object) -> None:
        """Handle errors reported by the process worker."""

        self.refresh_in_progress = False
        self.termination_in_progress = False

        self.refresh_button.setEnabled(True)
        self.terminate_button.setEnabled(False)

        message = str(error)

        if not message:
            message = "An unknown process worker error occurred."

        self._show_process_error(message)

        if self.isVisible() and not self.worker_shutdown_complete:
            self.refresh_timer.start()

    def _show_process_error(self, message: str) -> None:
        """Display a non-fatal process error in the page."""

        self.action_status_label.setText(
            f"Process error: {message}"
        )
        self.action_status_label.setStyleSheet(
            "color: #ff6b7a;"
        )

    def _remember_current_selection(self) -> None:
        """Remember the selected process before refreshing."""

        if self.selected_process is None:
            self.selection_to_restore = None
            return

        pid = self._safe_int(
            self.selected_process.get("pid")
        )
        create_time = self._safe_float(
            self.selected_process.get("create_time", 0.0)
        )

        self.selection_to_restore = (
            pid,
            create_time,
        )

    def _restore_previous_selection(self) -> None:
        """Restore the selected process after rebuilding the table."""

        if self.selection_to_restore is None:
            return

        target_pid, target_create_time = (
            self.selection_to_restore
        )

        for row in range(self.process_table.rowCount()):
            name_item = self.process_table.item(row, 0)

            if name_item is None:
                continue

            process = name_item.data(
                self.PROCESS_DATA_ROLE
            )

            if not isinstance(process, dict):
                continue

            process_pid = self._safe_int(
                process.get("pid")
            )
            process_create_time = self._safe_float(
                process.get("create_time", 0.0)
            )

            same_pid = process_pid == target_pid

            same_creation_time = (
                target_create_time == 0.0
                or process_create_time == 0.0
                or abs(
                    process_create_time - target_create_time
                ) < 0.01
            )

            if same_pid and same_creation_time:
                self.process_table.selectRow(row)
                break

        self.selection_to_restore = None

    def _process_is_protected(
        self,
        process: dict[str, Any],
    ) -> bool:
        """Determine whether a process should be protected."""

        pid = self._safe_int(process.get("pid"))
        name = str(
            process.get("name") or ""
        ).strip().lower()

        if bool(process.get("is_protected")):
            return True

        if bool(process.get("protected")):
            return True

        if process.get("can_terminate") is False:
            return True

        if process.get("termination_allowed") is False:
            return True

        if pid in {0, 1, 4, os.getpid()}:
            return True

        protected_names = {
            "system",
            "system idle process",
            "registry",
            "smss.exe",
            "csrss.exe",
            "wininit.exe",
            "services.exe",
            "lsass.exe",
        }

        return name in protected_names

    def _protection_reason(
        self,
        process: dict[str, Any],
    ) -> str:
        """Return a human-readable process protection reason."""

        provided_reason = (
            process.get("protection_reason")
            or process.get("protected_reason")
            or process.get("reason")
        )

        if provided_reason:
            return str(provided_reason)

        pid = self._safe_int(process.get("pid"))

        if pid == os.getpid():
            return "Sentinel AI cannot terminate itself."

        if pid in {0, 1, 4}:
            return "This is a critical operating-system process."

        return "This process is protected for system safety."

    @staticmethod
    def _safe_int(value: object) -> int:
        """Convert a value to an integer safely."""

        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _safe_float(value: object) -> float:
        """Convert a value to a floating-point number safely."""

        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def showEvent(self, event: QShowEvent) -> None:
        """Start process updates when this page becomes visible."""

        super().showEvent(event)

        if self.worker_shutdown_complete:
            return

        self.refresh_timer.start()

        if (
            not self.refresh_in_progress
            and not self.termination_in_progress
        ):
            QTimer.singleShot(
                0,
                self.request_process_refresh,
            )

    def hideEvent(self, event: QHideEvent) -> None:
        """Stop automatic updates while the page is hidden."""

        self.refresh_timer.stop()
        super().hideEvent(event)

    def shutdown_worker(self) -> None:
        """Stop the worker thread before application shutdown."""

        if self.worker_shutdown_complete:
            return

        self.worker_shutdown_complete = True
        self.refresh_timer.stop()

        if hasattr(self, "process_thread"):
            if self.process_thread.isRunning():
                self.process_thread.requestInterruption()
                self.process_thread.quit()
                self.process_thread.wait(5000)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Clean up the worker when this page is closed directly."""

        self.shutdown_worker()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = ProcessesPage()
    window.setWindowTitle("Sentinel AI - Process Manager")
    window.resize(1100, 720)
    window.show()

    sys.exit(app.exec())
