"""Backend service for reading and safely controlling system processes."""

from __future__ import annotations

import os
from typing import Any

import psutil


class ProcessManager:
    """Provide process information and guarded process-control operations."""

    PROTECTED_PROCESS_NAMES = {
        "system",
        "system idle process",
        "registry",
        "secure system",
        "memory compression",
        "smss.exe",
        "csrss.exe",
        "wininit.exe",
        "services.exe",
        "lsass.exe",
        "winlogon.exe",
        "fontdrvhost.exe",
    }

    PROTECTED_PIDS = {0, 4}

    @staticmethod
    def _result(
        success: bool,
        message: str,
        *,
        code: str,
        process: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create a consistent response for frontend code."""

        return {
            "success": success,
            "message": message,
            "code": code,
            "process": process,
        }

    @staticmethod
    def _normalize_name(name: str | None) -> str:
        """Normalize a process name before comparing it."""

        return (name or "").strip().lower()

    @classmethod
    def _is_protected_name(cls, name: str | None) -> bool:
        """Return True when the supplied process name is protected."""

        return cls._normalize_name(name) in cls.PROTECTED_PROCESS_NAMES

    @staticmethod
    def _safe_process_info(proc: psutil.Process) -> dict[str, Any]:
        """Read basic information from a process."""

        with proc.oneshot():
            return {
                "pid": proc.pid,
                "name": proc.name(),
                "status": proc.status(),
                "cpu": round(proc.cpu_percent(interval=None), 1),
                "memory": round(proc.memory_percent(), 1),
                "create_time": proc.create_time(),
            }

    @classmethod
    def get_processes(cls) -> list[dict[str, Any]]:
        """
        Return running processes.

        Processes that disappear or cannot be inspected are skipped.
        Results are ordered by memory usage from highest to lowest.
        """

        processes: list[dict[str, Any]] = []

        for proc in psutil.process_iter(
            [
                "pid",
                "name",
                "status",
                "cpu_percent",
                "memory_percent",
                "create_time",
            ]
        ):
            try:
                info = proc.info

                processes.append(
                    {
                        "pid": int(info.get("pid") or 0),
                        "name": info.get("name") or "Unknown",
                        "status": info.get("status") or "Unknown",
                        "cpu": round(float(info.get("cpu_percent") or 0.0), 1),
                        "memory": round(
                            float(info.get("memory_percent") or 0.0),
                            1,
                        ),
                        "create_time": float(info.get("create_time") or 0.0),
                    }
                )
            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
                TypeError,
                ValueError,
            ):
                continue

        processes.sort(
            key=lambda item: (item["memory"], item["cpu"]),
            reverse=True,
        )

        return processes

    @classmethod
    def get_process(cls, pid: int) -> dict[str, Any] | None:
        """Return information for one process, or None if unavailable."""

        try:
            parsed_pid = int(pid)

            if parsed_pid <= 0:
                return None

            process = psutil.Process(parsed_pid)
            return cls._safe_process_info(process)

        except (
            TypeError,
            ValueError,
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess,
        ):
            return None

    @classmethod
    def validate_termination_request(
        cls,
        pid: int,
        *,
        expected_name: str | None = None,
        expected_create_time: float | None = None,
    ) -> dict[str, Any]:
        """
        Validate a request before terminating a process.

        The expected creation time prevents a newly created process from being
        mistaken for a process that previously used the same PID.
        """

        try:
            parsed_pid = int(pid)
        except (TypeError, ValueError):
            return cls._result(
                False,
                "The selected PID is invalid.",
                code="invalid_pid",
            )

        if parsed_pid <= 0:
            return cls._result(
                False,
                "The selected PID must be greater than zero.",
                code="invalid_pid",
            )

        if parsed_pid == os.getpid():
            return cls._result(
                False,
                "Sentinel AI cannot terminate its own process.",
                code="self_protected",
            )

        if parsed_pid in cls.PROTECTED_PIDS:
            return cls._result(
                False,
                f"PID {parsed_pid} is protected.",
                code="protected_pid",
            )

        try:
            proc = psutil.Process(parsed_pid)

            with proc.oneshot():
                actual_name = proc.name()
                actual_create_time = proc.create_time()
                actual_status = proc.status()

            process_info = {
                "pid": parsed_pid,
                "name": actual_name,
                "status": actual_status,
                "create_time": actual_create_time,
            }

            if not proc.is_running():
                return cls._result(
                    False,
                    "The selected process is no longer running.",
                    code="not_running",
                    process=process_info,
                )

            if cls._is_protected_name(actual_name):
                return cls._result(
                    False,
                    f"{actual_name} is a protected system process.",
                    code="protected_name",
                    process=process_info,
                )

            if expected_name:
                normalized_expected = cls._normalize_name(expected_name)
                normalized_actual = cls._normalize_name(actual_name)

                if normalized_expected != normalized_actual:
                    return cls._result(
                        False,
                        "The PID now belongs to a different process name. "
                        "Refresh the process list and try again.",
                        code="identity_changed",
                        process=process_info,
                    )

            if expected_create_time is not None:
                try:
                    expected_time = float(expected_create_time)
                except (TypeError, ValueError):
                    return cls._result(
                        False,
                        "The process identity information is invalid.",
                        code="invalid_identity",
                        process=process_info,
                    )

                if abs(actual_create_time - expected_time) > 0.01:
                    return cls._result(
                        False,
                        "The PID has been reused by another process. "
                        "Refresh the process list and try again.",
                        code="pid_reused",
                        process=process_info,
                    )

            return cls._result(
                True,
                "The process passed the safety checks.",
                code="validated",
                process=process_info,
            )

        except psutil.NoSuchProcess:
            return cls._result(
                False,
                "The selected process no longer exists.",
                code="not_found",
            )
        except psutil.AccessDenied:
            return cls._result(
                False,
                "Access was denied while validating the process.",
                code="access_denied",
            )
        except psutil.ZombieProcess:
            return cls._result(
                False,
                "The selected process is a zombie process.",
                code="zombie_process",
            )
        except Exception as error:
            return cls._result(
                False,
                f"Unexpected validation error: {error}",
                code="unexpected_error",
            )

    @classmethod
    def terminate_process(
        cls,
        pid: int,
        *,
        expected_name: str | None = None,
        expected_create_time: float | None = None,
        timeout: float = 3.0,
    ) -> dict[str, Any]:
        """
        Validate and terminate one process.

        This method does not automatically force-kill the process after a
        timeout. Force-kill should remain a separate explicit user action.
        """

        validation = cls.validate_termination_request(
            pid,
            expected_name=expected_name,
            expected_create_time=expected_create_time,
        )

        if not validation["success"]:
            return validation

        process_info = validation["process"]
        parsed_pid = int(pid)

        try:
            proc = psutil.Process(parsed_pid)

            # Repeat the identity check immediately before termination.
            current_create_time = proc.create_time()

            if expected_create_time is not None:
                if abs(current_create_time - float(expected_create_time)) > 0.01:
                    return cls._result(
                        False,
                        "The process identity changed before termination. "
                        "No action was taken.",
                        code="pid_reused",
                        process=process_info,
                    )

            proc.terminate()
            proc.wait(timeout=timeout)

            return cls._result(
                True,
                (
                    f"{process_info['name']} "
                    f"(PID {process_info['pid']}) was terminated."
                ),
                code="terminated",
                process=process_info,
            )

        except psutil.TimeoutExpired:
            return cls._result(
                False,
                (
                    f"{process_info['name']} did not exit within "
                    f"{timeout:.1f} seconds. No force-kill was performed."
                ),
                code="timeout",
                process=process_info,
            )
        except psutil.NoSuchProcess:
            # The process may have exited after the request was issued.
            return cls._result(
                True,
                "The process is no longer running.",
                code="already_stopped",
                process=process_info,
            )
        except psutil.AccessDenied:
            return cls._result(
                False,
                "Access denied. Sentinel AI does not have permission "
                "to terminate this process.",
                code="access_denied",
                process=process_info,
            )
        except psutil.ZombieProcess:
            return cls._result(
                False,
                "The selected process became a zombie process.",
                code="zombie_process",
                process=process_info,
            )
        except Exception as error:
            return cls._result(
                False,
                f"Unexpected termination error: {error}",
                code="unexpected_error",
                process=process_info,
            )


if __name__ == "__main__":
    manager = ProcessManager()
    running_processes = manager.get_processes()

    print(f"Processes found: {len(running_processes)}")

    for process in running_processes[:10]:
        print(process)
