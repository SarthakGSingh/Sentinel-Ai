"""Processes page for viewing and safely terminating running processes."""

from __future__ import annotations

import sys
from typing import Any

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor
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

from backend.services.process_manager import ProcessManager
from backend.workers.process_worker import ProcessWorker


class NumericTableWidgetItem(QTableWidgetItem):
    """Table item that sorts using a numeric value."""

    def __init__(self, text: str, numeric_value: float) -> None:
        super().__init__(text)
        self.numeric_value = numeric_value

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, NumericTableWidgetItem):
            return self.numeric_value < other.numeric_value

        return super().__lt__(other)


class ProcessesPage(QWidget):
    """Display processes without blocking the GUI thread."""

    PROCESS_DATA_ROLE = Qt.ItemDataRole.UserRole

    refresh_requested = Signal()
    termination_requested = Signal(int, str, float)
def showEvent(self, event) -> None:
    """Start monitoring when this page becomes visible."""

    super().showEvent(event)

    if not self.refresh_timer.isActive():
        self.refresh_timer.start()

    self.request_process_refresh()


def hideEvent(self, event) -> None:
    """Stop automatic refresh while another page is visible."""

    self.refresh_timer.stop()
    super().hideEvent(event)


    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.process_manager = ProcessManager()
        self.all_processes = []
        self.selected_process = None

        self.refresh_in_progress = False
        self.termination_in_progress = False
        self.selection_to_restore = None
        self.worker_shutdown_complete = False

        self._build_ui()
        self._setup_worker()
        self._connect_signals()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(5000)
        self.refresh_timer.timeout.connect(
            self.request_process_refresh
        )
        self.refresh_timer.start()
        self.request_process_refresh()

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


    def _build_ui(self) -> None:
        """Create the page interface."""

        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(24, 24, 24, 24)
        page_layout.setSpacing(16)

        title = QLabel("Process Manager")
        title.setObjectName("pageTitle")
        title.setStyleSheet(
            """
            QLabel {
                color: #f4f7ff;
                font-size: 26px;
                font-weight: 700;
            }
            """
        )
        page_layout.addWidget(title)

        subtitle = QLabel(
            "Inspect running processes and terminate a selected "
            "non-system process."
        )
        subtitle.setStyleSheet(
            """
            QLabel {
                color: #9aa6bd;
                font-size: 13px;
            }
            """
        )
        page_layout.addWidget(subtitle)

        toolbar_layout = QHBoxLayout()
        toolbar_layout.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by process name or PID...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumHeight(38)
        toolbar_layout.addWidget(self.search_input, 1)

        self.process_count_label = QLabel("0 processes")
        self.process_count_label.setMinimumWidth(110)
        self.process_count_label.setStyleSheet("color: #9aa6bd;")
        toolbar_layout.addWidget(self.process_count_label)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setMinimumHeight(38)
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        toolbar_layout.addWidget(self.refresh_button)

        page_layout.addLayout(toolbar_layout)

        self.process_table = QTableWidget()
        self.process_table.setColumnCount(5)
        self.process_table.setHorizontalHeaderLabels(
            ["Name", "PID", "Status", "CPU", "Memory"]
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

        header = self.process_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        page_layout.addWidget(self.process_table, 1)

        details_frame = QFrame()
        details_frame.setObjectName("processDetailsFrame")
        details_frame.setStyleSheet(
            """
            QFrame#processDetailsFrame {
                background-color: #161d2c;
                border: 1px solid #29344a;
                border-radius: 10px;
            }
            """
        )

        details_layout = QVBoxLayout(details_frame)
        details_layout.setContentsMargins(16, 14, 16, 14)
        details_layout.setSpacing(10)

        details_title = QLabel("Selected Process")
        details_title.setStyleSheet(
            """
            QLabel {
                color: #f4f7ff;
                font-size: 15px;
                font-weight: 600;
            }
            """
        )
        details_layout.addWidget(details_title)

        self.details_label = QLabel("Select a process to view its details.")
        self.details_label.setWordWrap(True)
        self.details_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.details_label.setStyleSheet("color: #aab4c8;")
        details_layout.addWidget(self.details_label)

        action_layout = QHBoxLayout()
        action_layout.setSpacing(12)

        self.action_status_label = QLabel("")
        self.action_status_label.setWordWrap(True)
        self.action_status_label.setStyleSheet("color: #9aa6bd;")
        action_layout.addWidget(self.action_status_label, 1)

        self.terminate_button = QPushButton("Terminate Process")
        self.terminate_button.setEnabled(False)
        self.terminate_button.setMinimumHeight(38)
        self.terminate_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.terminate_button.setStyleSheet(
            """
            QPushButton {
                background-color: #b9384f;
                border: none;
                border-radius: 6px;
                color: white;
                font-weight: 600;
                padding: 8px 16px;
            }

            QPushButton:hover {
                background-color: #d2475f;
            }

            QPushButton:pressed {
                background-color: #972d40;
            }

            QPushButton:disabled {
                background-color: #4b3440;
                color: #8e7a82;
            }
            """
        )
        action_layout.addWidget(self.terminate_button)

        details_layout.addLayout(action_layout)
        page_layout.addWidget(details_frame)

    def _connect_signals(self) -> None:
        """Connect widget events to their handlers."""

        self.search_input.textChanged.connect(self.apply_filter)
        self.refresh_button.clicked.connect(
            self.request_process_refresh
        )
        self.process_table.itemSelectionChanged.connect(
            self.on_process_selected
        )
        self.terminate_button.clicked.connect(
            self.confirm_process_termination
        )

    def request_process_refresh(self) -> None:
        """Ask the worker to collect processes without blocking the UI."""

        if self.refresh_in_progress:
            return

        if self.termination_in_progress:
            return

        if not self.process_thread.isRunning():
            return

        self.selection_to_restore = self._selected_identity()
        self.refresh_in_progress = True
        self.refresh_button.setEnabled(False)
        self.process_count_label.setText("Refreshing...")

        self.refresh_requested.emit()


    def _on_processes_ready(
        self,
        processes: list[dict[str, Any]],
    ) -> None:
        """Receive process information in the GUI thread."""

        try:
            self.all_processes = processes
            self.apply_filter()

            if self.selection_to_restore is not None:
                self._restore_selection(*self.selection_to_restore)

            if self.process_table.currentRow() < 0:
                self._clear_selection_details()
        finally:
            self.selection_to_restore = None
            self.refresh_in_progress = False
            self.refresh_button.setEnabled(True)

    def _on_worker_error(self, message: str) -> None:
        """Display a process-worker error without crashing Sentinel."""

        self.refresh_in_progress = False
        self.termination_in_progress = False
        self.refresh_button.setEnabled(True)

        self.action_status_label.setText(message)
        self.action_status_label.setStyleSheet("color: #ff6b7a;")


    def apply_filter(self) -> None:
        """Filter the displayed list using the search text."""

        query = self.search_input.text().strip().lower()

        if query:
            visible_processes = [
                process
                for process in self.all_processes
                if query in str(process["name"]).lower()
                or query in str(process["pid"])
                or query in str(process["status"]).lower()
            ]
        else:
            visible_processes = self.all_processes

        self._populate_table(visible_processes)

        self.process_count_label.setText(
            f"{len(visible_processes)} processes"
        )

    def _populate_table(
        self,
        processes: list[dict[str, Any]],
    ) -> None:
        """Put process dictionaries into the process table."""

        sorting_enabled = self.process_table.isSortingEnabled()
        self.process_table.setUpdatesEnabled(False)
        self.process_table.setSortingEnabled(False)
        self.process_table.blockSignals(True)

        try:
            self.process_table.clearContents()
            self.process_table.setRowCount(len(processes))

            for row, process in enumerate(processes):
                name_item = QTableWidgetItem(str(process["name"]))
                name_item.setData(self.PROCESS_DATA_ROLE, process)

                pid_item = NumericTableWidgetItem(
                    str(process["pid"]),
                    float(process["pid"]),
                )

                status_item = QTableWidgetItem(str(process["status"]))

                cpu_value = float(process.get("cpu", 0.0))
                cpu_item = NumericTableWidgetItem(
                    f"{cpu_value:.1f}%",
                    cpu_value,
                )

                memory_value = float(process.get("memory", 0.0))
                memory_item = NumericTableWidgetItem(
                    f"{memory_value:.1f}%",
                    memory_value,
                )

                if ProcessManager._is_protected_name(process["name"]):
                    protected_color = QColor("#8f98aa")

                    for item in (
                        name_item,
                        pid_item,
                        status_item,
                        cpu_item,
                        memory_item,
                    ):
                        item.setForeground(protected_color)

                    name_item.setToolTip(
                        "Sentinel AI protects this system process."
                    )

                self.process_table.setItem(row, 0, name_item)
                self.process_table.setItem(row, 1, pid_item)
                self.process_table.setItem(row, 2, status_item)
                self.process_table.setItem(row, 3, cpu_item)
                self.process_table.setItem(row, 4, memory_item)
        finally:
            self.process_table.blockSignals(False)
            self.process_table.setSortingEnabled(sorting_enabled)

    def on_process_selected(self) -> None:
        """Update the details panel from the selected table row."""

        selected_rows = self.process_table.selectionModel().selectedRows()

        if not selected_rows:
            self._clear_selection_details()
            return

        row = selected_rows[0].row()
        name_item = self.process_table.item(row, 0)

        if name_item is None:
            self._clear_selection_details()
            return

        process = name_item.data(self.PROCESS_DATA_ROLE)

        if not isinstance(process, dict):
            self._clear_selection_details()
            return

        self.selected_process = process

        name = process.get("name", "Unknown")
        pid = process.get("pid", "Unknown")
        status = process.get("status", "Unknown")
        cpu = float(process.get("cpu", 0.0))
        memory = float(process.get("memory", 0.0))

        self.details_label.setText(
            f"Name: {name}\n"
            f"PID: {pid}\n"
            f"Status: {status}\n"
            f"CPU: {cpu:.1f}%\n"
            f"Memory: {memory:.1f}%"
        )

        is_protected = (
            int(pid) in ProcessManager.PROTECTED_PIDS
            or ProcessManager._is_protected_name(str(name))
        )

        if is_protected:
            self.terminate_button.setEnabled(False)
            self.action_status_label.setText(
                "This process is protected by Sentinel AI."
            )
            self.action_status_label.setStyleSheet("color: #f5b942;")
        else:
            self.terminate_button.setEnabled(True)
            self.action_status_label.setText(
                "Termination requires confirmation."
            )
            self.action_status_label.setStyleSheet("color: #9aa6bd;")

    def _clear_selection_details(self) -> None:
        """Reset the details area when no process is selected."""

        self.selected_process = None
        self.details_label.setText(
            "Select a process to view its details."
        )
        self.terminate_button.setEnabled(False)

    def _selected_identity(self) -> tuple[int, float] | None:
        """Return the selected PID and creation time."""

        if not self.selected_process:
            return None

        try:
            return (
                int(self.selected_process["pid"]),
                float(self.selected_process.get("create_time", 0.0)),
            )
        except (KeyError, TypeError, ValueError):
            return None

    def _restore_selection(
        self,
        pid: int,
        create_time: float,
    ) -> None:
        """Restore selection if the same process still exists."""

        for row in range(self.process_table.rowCount()):
            name_item = self.process_table.item(row, 0)

            if name_item is None:
                continue

            process = name_item.data(self.PROCESS_DATA_ROLE)

            if not isinstance(process, dict):
                continue

            same_pid = int(process.get("pid", -1)) == pid
            same_creation = (
                abs(
                    float(process.get("create_time", 0.0))
                    - create_time
                )
                <= 0.01
            )

            if same_pid and same_creation:
                self.process_table.selectRow(row)
                return

    def confirm_process_termination(self) -> None:
        """Ask for confirmation and then request process termination."""

        process = self.selected_process

        if not process:
            QMessageBox.information(
                self,
                "No Process Selected",
                "Select a process before requesting termination.",
            )
            return

        name = str(process.get("name", "Unknown"))
        pid = int(process.get("pid", 0))
        create_time = float(process.get("create_time", 0.0))

        validation = self.process_manager.validate_termination_request(
            pid,
            expected_name=name,
            expected_create_time=create_time,
        )

        if not validation["success"]:
            QMessageBox.warning(
                self,
                "Termination Blocked",
                validation["message"],
            )
            self.request_process_refresh()
            return

        message_box = QMessageBox(self)
        message_box.setIcon(QMessageBox.Icon.Warning)
        message_box.setWindowTitle("Confirm Process Termination")
        message_box.setText("Terminate the selected process?")
        message_box.setInformativeText(
            f"Name: {name}\n"
            f"PID: {pid}\n\n"
            "Unsaved data in this application may be lost.\n"
            "Only continue if you recognize this process."
        )
        message_box.setStandardButtons(
            QMessageBox.StandardButton.Cancel
            | QMessageBox.StandardButton.Yes
        )
        message_box.setDefaultButton(
            QMessageBox.StandardButton.Cancel
        )

        yes_button = message_box.button(
            QMessageBox.StandardButton.Yes
        )
        yes_button.setText("Terminate")

        choice = message_box.exec()

        if choice != QMessageBox.StandardButton.Yes:
            self.action_status_label.setText(
                "Termination was cancelled."
            )
            self.action_status_label.setStyleSheet("color: #9aa6bd;")
            return

        self._terminate_selected_process(
            pid=pid,
            name=name,
            create_time=create_time,
        )

    def _terminate_selected_process(
        self,
        *,
        pid: int,
        name: str,
        create_time: float,
    ) -> None:
        """Request process termination in the background worker."""

        if self.termination_in_progress:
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
        result: dict[str, Any],
    ) -> None:
        """Handle the worker's termination result in the GUI thread."""

        self.termination_in_progress = False
        self.selected_process = None
        self.refresh_button.setEnabled(True)

        if result.get("success"):
            message = result.get(
                "message",
                "The process was terminated.",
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
            message = result.get(
                "message",
                "The termination request failed.",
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


def run_standalone() -> None:
    """Run this page independently for development testing."""

    app = QApplication.instance()

    if app is None:
        app = QApplication(sys.argv)

    page = ProcessesPage()
    page.resize(1050, 700)
    page.setWindowTitle("Sentinel AI — Process Manager")
    page.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    run_standalone()

def shutdown_worker(self) -> None:
    """Stop the process worker before Qt destroys its thread."""

    if self.worker_shutdown_complete:
        return

    self.worker_shutdown_complete = True
    self.refresh_timer.stop()

    if self.process_thread.isRunning():
        self.process_thread.quit()

        if not self.process_thread.wait(5000):
            print(
                "Warning: process worker did not stop "
                "within five seconds."
            )

