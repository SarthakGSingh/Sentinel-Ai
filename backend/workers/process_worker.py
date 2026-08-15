"""Background worker for process-monitoring operations."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot

from backend.services.process_manager import ProcessManager


class ProcessWorker(QObject):
    """Run process operations outside the Qt GUI thread."""

    processes_ready = Signal(object)
    termination_finished = Signal(object)
    error_occurred = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.process_manager = ProcessManager()

    @Slot()
    def collect_processes(self) -> None:
        """Collect running processes in the worker thread."""

        try:
            processes = self.process_manager.get_processes()
            self.processes_ready.emit(processes)
        except Exception as error:
            self.error_occurred.emit(
                f"Could not collect process information: {error}"
            )

    @Slot(int, str, float)
    def terminate_process(
        self,
        pid: int,
        expected_name: str,
        expected_create_time: float,
    ) -> None:
        """Terminate a validated process in the worker thread."""

        try:
            result = self.process_manager.terminate_process(
                pid,
                expected_name=expected_name,
                expected_create_time=expected_create_time,
                timeout=3.0,
            )
            self.termination_finished.emit(result)
        except Exception as error:
            self.termination_finished.emit(
                {
                    "success": False,
                    "code": "worker_error",
                    "message": f"Process operation failed: {error}",
                    "process": None,
                }
            )
