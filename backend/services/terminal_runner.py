"""Guarded command execution for the terminal page."""

from __future__ import annotations

import shlex
import subprocess
from typing import Any


class TerminalRunner:
    """Run a small allowlist of read-only commands."""

    ALLOWED_COMMANDS = {
        "dir",
        "echo",
        "hostname",
        "ipconfig",
        "ping",
        "ver",
        "where",
        "whoami",
    }
    CMD_BUILTINS = {"dir", "echo", "ver"}
    SHELL_OPERATORS = {"&", "|", ";", "<", ">", "`"}

    @classmethod
    def run(cls, command_text: str, timeout: int = 10) -> dict[str, Any]:
        valid, error, parts = cls.validate(command_text)
        if not valid:
            return {
                "success": False,
                "output": "",
                "error": error,
            }

        if parts is None:
            return {
                "success": False,
                "output": "",
                "error": "Enter a command first.",
            }

        executable = parts[0].lower()

        run_parts = parts

        if executable in cls.CMD_BUILTINS:
            run_parts = ["cmd.exe", "/c", *parts]

        try:
            completed = subprocess.run(
                run_parts,
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
            )
        except FileNotFoundError:
            return {
                "success": False,
                "output": "",
                "error": f"{parts[0]} was not found.",
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": "",
                "error": f"Command timed out after {timeout} seconds.",
            }

        return {
            "success": completed.returncode == 0,
            "output": completed.stdout,
            "error": completed.stderr,
            "returncode": completed.returncode,
        }

    @classmethod
    def validate(cls, command_text: str) -> tuple[bool, str, list[str] | None]:
        """Validate the command before passing it to a Windows executable."""

        command_text = command_text.strip()
        if not command_text:
            return False, "Enter a command first.", None

        if any(operator in command_text for operator in cls.SHELL_OPERATORS):
            return (
                False,
                "Shell operators are not allowed in Sentinel terminal.",
                None,
            )

        if "\n" in command_text or "\r" in command_text:
            return False, "Multi-line commands are not allowed.", None

        try:
            parts = shlex.split(command_text, posix=False)
        except ValueError as error:
            return False, str(error), None

        if not parts:
            return False, "Enter a command first.", None

        executable = parts[0].lower()
        if executable not in cls.ALLOWED_COMMANDS:
            return (
                False,
                f"{parts[0]} is not allowed in Sentinel terminal.",
                None,
            )

        return True, "", parts
