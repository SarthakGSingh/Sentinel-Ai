"""Application discovery and guarded launching."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class KnownApplication:
    name: str
    command: tuple[str, ...]
    category: str


class AppLauncher:
    """Expose a small allowlist of common Windows applications."""

    KNOWN_APPS = [
        KnownApplication("Chrome", ("chrome.exe",), "Browser"),
        KnownApplication("Notepad", ("notepad.exe",), "Utility"),
        KnownApplication("Calculator", ("calc.exe",), "Utility"),
        KnownApplication("Paint", ("mspaint.exe",), "Creative"),
        KnownApplication("File Explorer", ("explorer.exe",), "System"),
        KnownApplication("Command Prompt", ("cmd.exe",), "Terminal"),
        KnownApplication("PowerShell", ("powershell.exe",), "Terminal"),
        KnownApplication("Task Manager", ("taskmgr.exe",), "System"),
        KnownApplication("VS Code", ("code.cmd",), "Developer"),
    ]

    @classmethod
    def list_applications(cls) -> list[dict[str, str]]:
        return [
            {
                "name": app.name,
                "command": " ".join(app.command),
                "category": app.category,
            }
            for app in cls.KNOWN_APPS
        ]

    @classmethod
    def launch(cls, name: str) -> dict[str, str | bool]:
        requested_name = name.strip().lower()

        for app in cls.KNOWN_APPS:
            if app.name.lower() == requested_name:
                subprocess.Popen(app.command)
                return {
                    "success": True,
                    "message": f"{app.name} launch requested.",
                }

        return {
            "success": False,
            "message": "That application is not in the allowlist.",
        }

    @staticmethod
    def common_start_locations() -> list[str]:
        locations = [
            os.environ.get("ProgramData", ""),
            os.environ.get("APPDATA", ""),
            str(Path.home() / "Desktop"),
        ]

        return [location for location in locations if location]
