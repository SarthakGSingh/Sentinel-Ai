"""Optional local Ollama planning for Sentinel's guarded action registry."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


class OllamaPlanner:
    """Ask a local Ollama model for structured, non-executable task plans."""

    DEFAULT_URL = "http://127.0.0.1:11434/api/generate"
    DEFAULT_MODEL = "llama3.2"

    @classmethod
    def plan(cls, user_request: str) -> dict[str, Any] | None:
        """Return a JSON plan or None when the local model is unavailable."""

        payload = {
            "model": os.getenv("SENTINEL_OLLAMA_MODEL", cls.DEFAULT_MODEL),
            "stream": False,
            "format": "json",
            "prompt": cls._prompt(user_request),
        }
        data = json.dumps(payload).encode("utf-8")
        request = Request(
            os.getenv("SENTINEL_OLLAMA_URL", cls.DEFAULT_URL),
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=3) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (URLError, OSError, TimeoutError, json.JSONDecodeError):
            return None

        raw_plan = body.get("response")
        if not isinstance(raw_plan, str):
            return None

        try:
            parsed = json.loads(raw_plan)
        except json.JSONDecodeError:
            return None

        return parsed if isinstance(parsed, dict) else None

    @staticmethod
    def _prompt(user_request: str) -> str:
        return f"""You are a planning assistant for a Windows desktop app.
Return JSON only, with this shape:
{{
  \"summary\": \"short plan summary\",
  \"actions\": [
    {{\"type\": \"create_directory\", \"path\": \"D:\\\\projects\"}}
  ],
  \"warnings\": [\"optional note\"]
}}

You may use only these action types:
- create_directory: path
- launch_application: name (Chrome, Notepad, Calculator, Paint, File Explorer,
  Command Prompt, PowerShell, Task Manager, or VS Code)
- list_directory: path
- search_files: path and query
- system_summary
- network_check
- list_processes
- run_terminal: command, limited to dir, echo, hostname, ipconfig, ping, ver,
  where, or whoami
- recycle_delete or permanent_delete: path
- copy_path or move_path: source and destination
- rename_path: source and new_name
- create_text_file: path and content
- write_document: path, content, overwrite (for DOCX, PDF, XLSX, images, code, text, or CSV)
- zip_path: source and archive
- extract_zip: archive and destination
- take_screenshot: optional path
- set_clipboard: text
- desktop_click: x and y
- desktop_type_text: text
- open_path: path
- power_action: action (shutdown, restart, lock, sleep, cancel_shutdown) and optional delay_seconds
- terminate_process: pid
- pip_package: action (install, uninstall, upgrade) and package
- winget_package: action (install, uninstall, upgrade) and package_id
- schedule_once: task_name, command, time in HH:MM
- service_action: action (start, stop, query) and service
- set_registry_value: root (HKCU or HKLM), key_path, value_name, value
- grant_permission: path, account, permission (R, M, or F)
- install_driver: inf_path

Do not return arbitrary shell scripts, raw registry commands, or actions that are
not listed. Any operation that changes the computer requires the user's final
confirmation, and administrator-only work must trigger Windows UAC. When a
request is unclear, return no actions and explain what information is missing.

User request: {user_request}
"""
