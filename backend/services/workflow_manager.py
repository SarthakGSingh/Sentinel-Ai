"""Scheduled-task and startup-entry helpers for Sentinel workflows."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any


class WorkflowManager:
    """Create user-approved Windows scheduled tasks and startup entries."""

    TASK_NAME_PATTERN = re.compile(r"^[A-Za-z0-9 _.-]{1,80}$")
    TIME_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

    @classmethod
    def schedule_once(
        cls,
        task_name: str,
        command: str,
        time_value: str,
    ) -> dict[str, Any]:
        if not cls.TASK_NAME_PATTERN.fullmatch(task_name):
            return {"success": False, "message": "The scheduled task name is invalid."}
        if not cls.TIME_PATTERN.fullmatch(time_value):
            return {"success": False, "message": "Use a 24-hour time such as 18:30."}
        if not command.strip():
            return {"success": False, "message": "A task command is required."}

        completed = subprocess.run(
            [
                "schtasks.exe",
                "/Create",
                "/TN",
                task_name,
                "/TR",
                command,
                "/SC",
                "ONCE",
                "/ST",
                time_value,
                "/F",
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        message = (completed.stdout or completed.stderr).strip()
        return {
            "success": completed.returncode == 0,
            "message": message or "Scheduled task request completed.",
        }

    @classmethod
    def remove_task(cls, task_name: str) -> dict[str, Any]:
        if not cls.TASK_NAME_PATTERN.fullmatch(task_name):
            return {"success": False, "message": "The scheduled task name is invalid."}
        completed = subprocess.run(
            ["schtasks.exe", "/Delete", "/TN", task_name, "/F"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        message = (completed.stdout or completed.stderr).strip()
        return {
            "success": completed.returncode == 0,
            "message": message or "Scheduled task removal completed.",
        }

    @staticmethod
    def add_startup_entry(name: str, command: str) -> dict[str, Any]:
        import winreg

        if not name.strip() or not command.strip():
            return {"success": False, "message": "Startup name and command are required."}
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.SetValueEx(key, name.strip(), 0, winreg.REG_SZ, command.strip())
        return {"success": True, "message": f"Added startup entry: {name.strip()}"}

    @staticmethod
    def remove_startup_entry(name: str) -> dict[str, Any]:
        import winreg

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE,
            ) as key:
                winreg.DeleteValue(key, name.strip())
        except FileNotFoundError:
            return {"success": False, "message": f"No startup entry named {name.strip()}."}
        return {"success": True, "message": f"Removed startup entry: {name.strip()}"}
