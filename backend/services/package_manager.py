"""Confirmed package-management operations for Sentinel."""

from __future__ import annotations

import re
import subprocess
import sys
from typing import Any


class PackageManager:
    """Run explicitly planned pip or winget operations."""

    PACKAGE_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")

    @classmethod
    def pip(cls, action: str, package: str) -> dict[str, Any]:
        if not cls.PACKAGE_PATTERN.fullmatch(package):
            return {"success": False, "message": "The Python package identifier is invalid."}
        if action == "install":
            arguments = [sys.executable, "-m", "pip", "install", package]
        elif action == "uninstall":
            arguments = [sys.executable, "-m", "pip", "uninstall", "-y", package]
        elif action == "upgrade":
            arguments = [sys.executable, "-m", "pip", "install", "--upgrade", package]
        else:
            return {"success": False, "message": f"Unknown pip action: {action}"}
        return cls._run(arguments)

    @classmethod
    def winget(cls, action: str, package_id: str) -> dict[str, Any]:
        if not cls.PACKAGE_PATTERN.fullmatch(package_id):
            return {"success": False, "message": "The winget package identifier is invalid."}
        if action not in {"install", "uninstall", "upgrade"}:
            return {"success": False, "message": f"Unknown winget action: {action}"}
        arguments = ["winget.exe", action, "--id", package_id, "--exact"]
        if action == "install":
            arguments.append("--accept-package-agreements")
            arguments.append("--accept-source-agreements")
        return cls._run(arguments)

    @staticmethod
    def _run(arguments: list[str]) -> dict[str, Any]:
        try:
            completed = subprocess.run(
                arguments,
                capture_output=True,
                text=True,
                timeout=300,
            )
        except FileNotFoundError:
            return {"success": False, "message": f"{arguments[0]} is not available."}
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Package operation timed out."}

        details = (completed.stdout or completed.stderr).strip()
        return {
            "success": completed.returncode == 0,
            "message": details or "Package operation completed.",
        }
