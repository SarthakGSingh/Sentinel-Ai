"""Windows operations that request UAC only when elevation is required."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any


class AdminOperations:
    """Request elevated service, registry, driver, and permission actions."""

    IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9_. -]{1,120}$")
    SERVICE_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,120}$")

    @classmethod
    def service(cls, action: str, service_name: str) -> dict[str, Any]:
        if not cls.SERVICE_PATTERN.fullmatch(service_name):
            return {"success": False, "message": "The Windows service name is invalid."}
        if action == "query":
            completed = subprocess.run(
                ["sc.exe", "query", service_name], capture_output=True, text=True, timeout=20
            )
            return {
                "success": completed.returncode == 0,
                "message": (completed.stdout or completed.stderr).strip(),
            }
        if action not in {"start", "stop"}:
            return {"success": False, "message": f"Unknown service action: {action}"}
        return cls._run_elevated("sc.exe", [action, service_name])

    @classmethod
    def set_registry_value(
        cls,
        root: str,
        key_path: str,
        value_name: str,
        value: str,
    ) -> dict[str, Any]:
        if root not in {"HKCU", "HKLM"} or not key_path.strip() or not value_name.strip():
            return {"success": False, "message": "Registry parameters are invalid."}
        command = ["add", f"{root}\\{key_path}", "/v", value_name, "/t", "REG_SZ", "/d", value, "/f"]
        if root == "HKCU":
            completed = subprocess.run(["reg.exe", *command], capture_output=True, text=True, timeout=20)
            return {
                "success": completed.returncode == 0,
                "message": (completed.stdout or completed.stderr).strip(),
            }
        return cls._run_elevated("reg.exe", command)

    @classmethod
    def grant_permission(cls, path_value: str, account: str, permission: str) -> dict[str, Any]:
        path = Path(path_value).expanduser().resolve()
        if not path.exists() or not account.strip() or permission not in {"R", "M", "F"}:
            return {"success": False, "message": "Permission request parameters are invalid."}
        return cls._run_elevated("icacls.exe", [str(path), "/grant", f"{account}:{permission}"])

    @classmethod
    def install_driver(cls, inf_path: str) -> dict[str, Any]:
        path = Path(inf_path).expanduser().resolve()
        if not path.exists() or path.suffix.lower() != ".inf":
            return {"success": False, "message": "Provide an existing .inf driver file."}
        return cls._run_elevated("pnputil.exe", ["/add-driver", str(path), "/install"])

    @staticmethod
    def _run_elevated(executable: str, arguments: list[str]) -> dict[str, Any]:
        quoted_arguments = ",".join(
            "'" + argument.replace("'", "''") + "'"
            for argument in arguments
        )
        command = (
            f"Start-Process -FilePath '{executable}' -ArgumentList {quoted_arguments} "
            "-Verb RunAs"
        )
        try:
            subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", command])
        except FileNotFoundError:
            return {"success": False, "message": "PowerShell is not available for the UAC request."}
        return {
            "success": True,
            "message": "Windows will ask for administrator approval to complete this action.",
        }
