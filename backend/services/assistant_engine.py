"""Natural-language task planning and execution for Sentinel AI."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.services.app_launcher import AppLauncher


@dataclass(frozen=True)
class AssistantAction:
    """One executable OS action planned from a user request."""

    action_type: str
    description: str
    parameters: dict[str, Any]
    requires_confirmation: bool = True


@dataclass(frozen=True)
class AssistantPlan:
    """A parsed user request with executable actions."""

    user_request: str
    summary: str
    actions: list[AssistantAction]
    warnings: list[str]

    @property
    def can_execute(self) -> bool:
        return bool(self.actions)


class AssistantEngine:
    """Translate simple natural language into safe OS actions."""

    DRIVE_PATTERN = re.compile(r"\b([a-z])\s*(?:drive|:)", re.IGNORECASE)
    NAMED_PATTERN = re.compile(
        r"(?:name(?:d)?|call(?:ed)?)\s+(?:it|them)?\s*(.+)",
        re.IGNORECASE,
    )
    FOLDER_WORDS = {"folder", "folders", "directory", "directories"}
    QUOTED_VALUE_PATTERN = re.compile(r'"([^"]+)"')
    ABSOLUTE_PATH_PATTERN = re.compile(r"([a-zA-Z]:\\[^\r\n]+)")

    @classmethod
    def plan(cls, user_request: str) -> AssistantPlan:
        request = user_request.strip()

        if not request:
            return AssistantPlan(
                user_request=user_request,
                summary="No request entered.",
                actions=[],
                warnings=["Enter a task for Sentinel to plan."],
            )

        lowered = request.lower()

        extended_plan = cls._plan_extended_action(request, lowered)
        if extended_plan is not None:
            return extended_plan

        if cls._looks_like_folder_creation(lowered):
            return cls._plan_folder_creation(request)

        if cls._looks_like_system_summary(lowered):
            return cls._single_action_plan(
                request,
                "Collect a system summary.",
                "system_summary",
                "Show current CPU, memory, disk, and battery status.",
            )

        if cls._looks_like_network_check(lowered):
            return cls._single_action_plan(
                request,
                "Run network diagnostics.",
                "network_check",
                "Check network interfaces and traffic counters.",
            )

        if cls._looks_like_process_list(lowered):
            return cls._single_action_plan(
                request,
                "List running processes.",
                "list_processes",
                "Show the most active running processes.",
            )

        if lowered.startswith(("open ", "launch ", "start ")):
            return cls._plan_application_launch(request)

        ollama_plan = cls._plan_with_ollama(request)
        if ollama_plan is not None:
            return ollama_plan

        return AssistantPlan(
            user_request=request,
            summary="Sentinel does not know how to perform this request yet.",
            actions=[],
            warnings=[
                "Supported actions include folders, allowlisted apps, and system checks.",
                "Start Ollama locally to translate broader requests into Sentinel's safe action registry.",
            ],
        )

    @classmethod
    def execute(cls, plan: AssistantPlan) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []

        for action in plan.actions:
            if action.action_type == "create_directory":
                results.append(cls._execute_create_directory(action))
            elif action.action_type == "launch_application":
                results.append(cls._execute_launch_application(action))
            elif action.action_type == "system_summary":
                results.append(cls._execute_system_summary())
            elif action.action_type == "network_check":
                results.append(cls._execute_network_check())
            elif action.action_type == "list_processes":
                results.append(cls._execute_list_processes())
            elif action.action_type == "list_directory":
                results.append(cls._execute_list_directory(action))
            elif action.action_type == "search_files":
                results.append(cls._execute_search_files(action))
            elif action.action_type == "run_terminal":
                results.append(cls._execute_terminal_command(action))
            else:
                results.append(cls._execute_extended_action(action))

        return results

    @classmethod
    def _plan_extended_action(
        cls,
        request: str,
        lowered: str,
    ) -> AssistantPlan | None:
        """Parse high-confidence OS commands that do not need an LLM."""

        if "clipboard" in lowered:
            text = cls._quoted_values(request)
            if text:
                return cls._confirmed_plan(
                    request,
                    "Copy text to the clipboard.",
                    "set_clipboard",
                    "Copy the provided text to the Windows clipboard.",
                    {"text": text[0]},
                )

        if any(word in lowered for word in ("delete", "remove", "recycle")):
            path = cls._first_path(request)
            if path is not None:
                permanent = "permanent" in lowered or "permanently" in lowered
                action_type = "permanent_delete" if permanent else "recycle_delete"
                description = (
                    f"Permanently delete: {path}"
                    if permanent
                    else f"Move to Recycle Bin: {path}"
                )
                warning = (
                    "This permanently removes the selected item."
                    if permanent
                    else "This moves the selected item to the Windows Recycle Bin."
                )
                return cls._confirmed_plan(
                    request,
                    "Prepare a deletion action.",
                    action_type,
                    description,
                    {"path": str(path)},
                    warnings=[warning],
                )

        if lowered.startswith("copy "):
            paths = cls._quoted_paths(request)
            if len(paths) >= 2:
                return cls._confirmed_plan(
                    request,
                    "Copy the requested item.",
                    "copy_path",
                    f"Copy {paths[0]} to {paths[1]}",
                    {"source": str(paths[0]), "destination": str(paths[1])},
                )

        if lowered.startswith("move "):
            paths = cls._quoted_paths(request)
            if len(paths) >= 2:
                return cls._confirmed_plan(
                    request,
                    "Move the requested item.",
                    "move_path",
                    f"Move {paths[0]} to {paths[1]}",
                    {"source": str(paths[0]), "destination": str(paths[1])},
                )

        if lowered.startswith("rename "):
            values = cls._quoted_values(request)
            if len(values) >= 2:
                source = cls._safe_path(values[0])
                if source is not None:
                    return cls._confirmed_plan(
                        request,
                        "Rename the requested item.",
                        "rename_path",
                        f"Rename {source.name} to {values[1]}",
                        {"source": str(source), "new_name": values[1]},
                    )

        if lowered.startswith(("zip ", "compress ")):
            paths = cls._quoted_paths(request)
            if len(paths) >= 2:
                return cls._confirmed_plan(
                    request,
                    "Create a ZIP archive.",
                    "zip_path",
                    f"Create archive {paths[1]} from {paths[0]}",
                    {"source": str(paths[0]), "archive": str(paths[1])},
                )

        if lowered.startswith(("extract ", "unzip ")):
            paths = cls._quoted_paths(request)
            if len(paths) >= 2:
                return cls._confirmed_plan(
                    request,
                    "Extract a ZIP archive.",
                    "extract_zip",
                    f"Extract {paths[0]} to {paths[1]}",
                    {"archive": str(paths[0]), "destination": str(paths[1])},
                )

        if lowered.startswith(("create file ", "write file ", "create text ")):
            values = cls._quoted_values(request)
            if len(values) >= 2:
                path = cls._safe_path(values[0])
                if path is not None:
                    return cls._confirmed_plan(
                        request,
                        "Create a text file.",
                        "create_text_file",
                        f"Create text file: {path}",
                        {"path": str(path), "content": values[1]},
                    )

        if lowered.startswith((
            "create document ",
            "create spreadsheet ",
            "create pdf ",
            "create image ",
            "edit document ",
            "edit spreadsheet ",
            "edit pdf ",
            "edit image ",
        )):
            values = cls._quoted_values(request)
            if len(values) >= 2:
                path = cls._safe_path(values[0])
                if path is not None:
                    overwrite = lowered.startswith("edit ")
                    verb = "Update" if overwrite else "Create"
                    return cls._confirmed_plan(
                        request,
                        f"{verb} the requested document.",
                        "write_document",
                        f"{verb} document: {path}",
                        {
                            "path": str(path),
                            "content": values[1],
                            "overwrite": overwrite,
                        },
                    )

        if "screenshot" in lowered:
            paths = cls._quoted_paths(request)
            return cls._confirmed_plan(
                request,
                "Take a screenshot.",
                "take_screenshot",
                "Capture all visible screens.",
                {"path": str(paths[0]) if paths else None},
            )

        if lowered.startswith("click at "):
            match = re.search(r"(\d+)\s*,\s*(\d+)", request)
            if match:
                x, y = int(match.group(1)), int(match.group(2))
                return cls._confirmed_plan(
                    request,
                    "Click at the requested screen position.",
                    "desktop_click",
                    f"Click at screen position {x}, {y}",
                    {"x": x, "y": y},
                    warnings=["This controls the currently focused desktop application."],
                )

        if lowered.startswith("type "):
            values = cls._quoted_values(request)
            if values:
                return cls._confirmed_plan(
                    request,
                    "Type text into the focused application.",
                    "desktop_type_text",
                    "Paste the provided text into the focused application.",
                    {"text": values[0]},
                    warnings=["This controls the currently focused desktop application."],
                )

        if "cancel shutdown" in lowered:
            return cls._confirmed_plan(
                request,
                "Cancel a pending shutdown.",
                "power_action",
                "Cancel pending shutdown",
                {"action": "cancel_shutdown", "delay_seconds": 0},
            )

        if any(word in lowered for word in ("shut down", "shutdown", "restart", "lock computer", "sleep computer")):
            action = "shutdown" if "shut" in lowered else "restart"
            if "lock" in lowered:
                action = "lock"
            elif "sleep" in lowered:
                action = "sleep"
            return cls._confirmed_plan(
                request,
                f"Prepare to {action} Windows.",
                "power_action",
                f"{action.title()} Windows",
                {"action": action, "delay_seconds": 30},
                warnings=["This changes the current Windows session."],
            )

        terminate_match = re.search(r"(?:terminate|kill|close)\s+(?:process\s+)?(\d+)\b", lowered)
        if terminate_match:
            return cls._plan_process_termination(request, int(terminate_match.group(1)))

        schedule_match = re.search(
            r"schedule\s+\"([^\"]+)\"\s+(?:at|for)\s+(\d{1,2}:\d{2})",
            request,
            re.IGNORECASE,
        )
        if schedule_match:
            command, time_value = schedule_match.groups()
            normalized_time = cls._normalize_time(time_value)
            if normalized_time:
                return cls._confirmed_plan(
                    request,
                    "Create a scheduled workflow.",
                    "schedule_once",
                    f"Schedule {command} at {normalized_time}",
                    {
                        "task_name": f"Sentinel {datetime.now():%Y%m%d%H%M%S}",
                        "command": command,
                        "time": normalized_time,
                    },
                )

        if lowered.startswith("add startup"):
            values = cls._quoted_values(request)
            if len(values) >= 2:
                return cls._confirmed_plan(
                    request,
                    "Add an application to Windows startup.",
                    "add_startup_entry",
                    f"Add startup entry: {values[0]}",
                    {"name": values[0], "command": values[1]},
                    warnings=["This launches the selected command when you sign in."],
                )

        if lowered.startswith("remove startup"):
            values = cls._quoted_values(request)
            if values:
                return cls._confirmed_plan(
                    request,
                    "Remove a Windows startup entry.",
                    "remove_startup_entry",
                    f"Remove startup entry: {values[0]}",
                    {"name": values[0]},
                )

        service_match = re.search(r"\b(start|stop|query)\s+service\s+([A-Za-z0-9_.-]+)", lowered)
        if service_match:
            action, service = service_match.groups()
            return cls._confirmed_plan(
                request,
                f"Prepare to {action} Windows service {service}.",
                "service_action",
                f"{action.title()} Windows service: {service}",
                {"action": action, "service": service},
                warnings=["Windows may ask for administrator approval."],
            )

        pip_match = re.search(r"\b(install|uninstall|upgrade)\s+pip\s+(?:package\s+)?([A-Za-z0-9_.-]+)", lowered)
        if pip_match:
            action, package = pip_match.groups()
            return cls._confirmed_plan(
                request,
                f"Prepare pip {action} action.",
                "pip_package",
                f"{action.title()} Python package: {package}",
                {"action": action, "package": package},
                warnings=["This changes the active Python environment."],
            )

        winget_match = re.search(r"\b(install|uninstall|upgrade)\s+winget\s+(?:package\s+)?([A-Za-z0-9_.-]+)", lowered)
        if winget_match:
            action, package_id = winget_match.groups()
            return cls._confirmed_plan(
                request,
                f"Prepare winget {action} action.",
                "winget_package",
                f"{action.title()} winget package: {package_id}",
                {"action": action, "package_id": package_id},
                warnings=["This installs, removes, or updates Windows software."],
            )

        if lowered.startswith(("open ", "launch ", "start ")):
            path = cls._first_path(request)
            if path is not None:
                return cls._confirmed_plan(
                    request,
                    "Open a local file, folder, or application.",
                    "open_path",
                    f"Open: {path}",
                    {"path": str(path)},
                )

        return None

    @classmethod
    def _plan_process_termination(cls, request: str, pid: int) -> AssistantPlan:
        from backend.services.process_manager import ProcessManager

        process = ProcessManager.get_process(pid)
        if process is None:
            return AssistantPlan(
                user_request=request,
                summary="The requested process is not available.",
                actions=[],
                warnings=["Refresh processes and use a current PID."],
            )
        return cls._confirmed_plan(
            request,
            "Prepare to terminate a process.",
            "terminate_process",
            f"Terminate {process['name']} (PID {pid})",
            {
                "pid": pid,
                "expected_name": process["name"],
                "expected_create_time": process["create_time"],
            },
            warnings=["Protected Windows processes will still be refused."],
        )

    @staticmethod
    def _confirmed_plan(
        request: str,
        summary: str,
        action_type: str,
        description: str,
        parameters: dict[str, Any],
        warnings: list[str] | None = None,
    ) -> AssistantPlan:
        return AssistantPlan(
            user_request=request,
            summary=summary,
            actions=[
                AssistantAction(
                    action_type=action_type,
                    description=description,
                    parameters=parameters,
                    requires_confirmation=True,
                )
            ],
            warnings=warnings or [],
        )

    @classmethod
    def _quoted_paths(cls, request: str) -> list[Path]:
        paths: list[Path] = []
        for value in cls._quoted_values(request):
            path = cls._safe_path(value)
            if path is not None:
                paths.append(path)
        return paths

    @classmethod
    def _first_path(cls, request: str) -> Path | None:
        quoted_paths = cls._quoted_paths(request)
        if quoted_paths:
            return quoted_paths[0]
        match = cls.ABSOLUTE_PATH_PATTERN.search(request)
        if not match:
            return None
        candidate = re.split(
            r"\s+(?:to|at|with|permanently|from)\b",
            match.group(1),
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].rstrip(".,; ")
        return cls._safe_path(candidate)

    @classmethod
    def _quoted_values(cls, request: str) -> list[str]:
        return [value.strip() for value in cls.QUOTED_VALUE_PATTERN.findall(request)]

    @staticmethod
    def _normalize_time(value: str) -> str | None:
        try:
            parsed = datetime.strptime(value, "%H:%M")
        except ValueError:
            return None
        return parsed.strftime("%H:%M")

    @classmethod
    def _looks_like_folder_creation(cls, lowered_request: str) -> bool:
        return "create" in lowered_request and any(
            word in lowered_request for word in cls.FOLDER_WORDS
        )

    @staticmethod
    def _looks_like_system_summary(lowered_request: str) -> bool:
        phrases = {
            "system summary",
            "system overview",
            "system status",
            "show cpu",
            "cpu usage",
            "performance",
            "battery",
        }
        return any(phrase in lowered_request for phrase in phrases)

    @staticmethod
    def _looks_like_network_check(lowered_request: str) -> bool:
        phrases = {
            "check network",
            "network diagnostics",
            "network status",
            "internet status",
            "ip address",
        }
        return any(phrase in lowered_request for phrase in phrases)

    @staticmethod
    def _looks_like_process_list(lowered_request: str) -> bool:
        phrases = {
            "running processes",
            "show processes",
            "list processes",
            "active processes",
            "running applications",
        }
        return any(phrase in lowered_request for phrase in phrases)

    @staticmethod
    def _single_action_plan(
        request: str,
        summary: str,
        action_type: str,
        description: str,
    ) -> AssistantPlan:
        return AssistantPlan(
            user_request=request,
            summary=summary,
            actions=[
                AssistantAction(
                    action_type=action_type,
                    description=description,
                    parameters={},
                    requires_confirmation=False,
                )
            ],
            warnings=[],
        )

    @classmethod
    def _plan_with_ollama(cls, request: str) -> AssistantPlan | None:
        """Validate a local-model response before it reaches execution."""

        from backend.services.ollama_planner import OllamaPlanner

        response = OllamaPlanner.plan(request)
        if response is None:
            return None

        raw_actions = response.get("actions")
        warnings = [str(item) for item in response.get("warnings", [])]
        if not isinstance(raw_actions, list):
            return AssistantPlan(
                user_request=request,
                summary=str(
                    response.get("summary")
                    or "Ollama could not form a safe plan."
                ),
                actions=[],
                warnings=warnings
                or ["The local model returned an invalid action list."],
            )

        actions: list[AssistantAction] = []
        rejected = 0
        for raw_action in raw_actions:
            action = cls._validate_ollama_action(raw_action)
            if action is None:
                rejected += 1
            else:
                actions.append(action)

        if rejected:
            warnings.append(
                f"Sentinel rejected {rejected} unsupported model action(s)."
            )

        return AssistantPlan(
            user_request=request,
            summary=str(response.get("summary") or "Ollama prepared a task plan."),
            actions=actions,
            warnings=warnings,
        )

    @classmethod
    def _validate_ollama_action(cls, raw_action: object) -> AssistantAction | None:
        if not isinstance(raw_action, dict):
            return None

        action_type = str(raw_action.get("type") or "").strip()
        if action_type == "create_directory":
            path = cls._safe_path(raw_action.get("path"))
            if path is not None:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Create folder: {path}",
                    parameters={"path": str(path)},
                )

        if action_type == "launch_application":
            requested_name = str(raw_action.get("name") or "").strip()
            known_names = {
                item["name"].lower(): item["name"]
                for item in AppLauncher.list_applications()
            }
            matched_name = known_names.get(requested_name.lower())
            if matched_name:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Launch application: {matched_name}",
                    parameters={"name": matched_name},
                )

        if action_type == "list_directory":
            path = cls._safe_path(raw_action.get("path"))
            if path is not None:
                return AssistantAction(
                    action_type=action_type,
                    description=f"List folder contents: {path}",
                    parameters={"path": str(path)},
                    requires_confirmation=False,
                )

        if action_type == "search_files":
            path = cls._safe_path(raw_action.get("path"))
            query = str(raw_action.get("query") or "").strip()
            if path is not None and query:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Search {path} for: {query}",
                    parameters={"path": str(path), "query": query},
                    requires_confirmation=False,
                )

        if action_type in {"system_summary", "network_check", "list_processes"}:
            descriptions = {
                "system_summary": "Collect a system summary.",
                "network_check": "Run network diagnostics.",
                "list_processes": "List running processes.",
            }
            return AssistantAction(
                action_type=action_type,
                description=descriptions[action_type],
                parameters={},
                requires_confirmation=False,
            )

        if action_type == "run_terminal":
            command = str(raw_action.get("command") or "").strip()
            if cls._is_safe_terminal_command(command):
                return AssistantAction(
                    action_type=action_type,
                    description=f"Run diagnostic command: {command}",
                    parameters={"command": command},
                )

        if action_type in {"recycle_delete", "permanent_delete", "open_path"}:
            path = cls._safe_path(raw_action.get("path"))
            if path is not None:
                verbs = {
                    "recycle_delete": "Move to Recycle Bin",
                    "permanent_delete": "Permanently delete",
                    "open_path": "Open",
                }
                return AssistantAction(
                    action_type=action_type,
                    description=f"{verbs[action_type]}: {path}",
                    parameters={"path": str(path)},
                )

        if action_type in {"copy_path", "move_path", "zip_path"}:
            source = cls._safe_path(raw_action.get("source"))
            destination_key = "archive" if action_type == "zip_path" else "destination"
            destination = cls._safe_path(raw_action.get(destination_key))
            if source is not None and destination is not None:
                verbs = {
                    "copy_path": "Copy",
                    "move_path": "Move",
                    "zip_path": "Create ZIP archive from",
                }
                return AssistantAction(
                    action_type=action_type,
                    description=f"{verbs[action_type]} {source} to {destination}",
                    parameters={
                        "source": str(source),
                        destination_key: str(destination),
                    },
                )

        if action_type == "extract_zip":
            archive = cls._safe_path(raw_action.get("archive"))
            destination = cls._safe_path(raw_action.get("destination"))
            if archive is not None and destination is not None:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Extract {archive} to {destination}",
                    parameters={"archive": str(archive), "destination": str(destination)},
                )

        if action_type == "rename_path":
            source = cls._safe_path(raw_action.get("source"))
            new_name = str(raw_action.get("new_name") or "").strip()
            if source is not None and new_name and not re.search(r'[<>:"/\\|?*]', new_name):
                return AssistantAction(
                    action_type=action_type,
                    description=f"Rename {source.name} to {new_name}",
                    parameters={"source": str(source), "new_name": new_name},
                )

        if action_type == "create_text_file":
            path = cls._safe_path(raw_action.get("path"))
            content = str(raw_action.get("content") or "")
            if path is not None and len(content) <= 1_000_000:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Create text file: {path}",
                    parameters={"path": str(path), "content": content},
                )

        if action_type == "take_screenshot":
            value = raw_action.get("path")
            path = cls._safe_path(value) if value else None
            if value is None or path is not None:
                return AssistantAction(
                    action_type=action_type,
                    description="Capture all visible screens.",
                    parameters={"path": str(path) if path else None},
                )

        if action_type == "set_clipboard":
            text = str(raw_action.get("text") or "")
            if text and len(text) <= 1_000_000:
                return AssistantAction(
                    action_type=action_type,
                    description="Copy text to the Windows clipboard.",
                    parameters={"text": text},
                )

        if action_type == "desktop_click":
            try:
                x, y = int(raw_action.get("x")), int(raw_action.get("y"))
            except (TypeError, ValueError):
                x, y = -1, -1
            if 0 <= x <= 100_000 and 0 <= y <= 100_000:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Click at screen position {x}, {y}",
                    parameters={"x": x, "y": y},
                )

        if action_type == "desktop_type_text":
            text = str(raw_action.get("text") or "")
            if text and len(text) <= 10_000:
                return AssistantAction(
                    action_type=action_type,
                    description="Paste text into the focused application.",
                    parameters={"text": text},
                )

        if action_type == "power_action":
            power_action = str(raw_action.get("action") or "").strip()
            if power_action in {"shutdown", "restart", "lock", "sleep", "cancel_shutdown"}:
                try:
                    delay_seconds = int(raw_action.get("delay_seconds") or 30)
                except (TypeError, ValueError):
                    delay_seconds = 30
                return AssistantAction(
                    action_type=action_type,
                    description=f"{power_action.title()} Windows",
                    parameters={
                        "action": power_action,
                        "delay_seconds": max(0, min(delay_seconds, 3600)),
                    },
                )

        if action_type in {"pip_package", "winget_package"}:
            action_name = str(raw_action.get("action") or "").strip()
            key = "package_id" if action_type == "winget_package" else "package"
            package = str(raw_action.get(key) or "").strip()
            if action_name in {"install", "uninstall", "upgrade"} and re.fullmatch(
                r"[A-Za-z0-9_.-]+", package
            ):
                return AssistantAction(
                    action_type=action_type,
                    description=f"{action_name.title()} package: {package}",
                    parameters={"action": action_name, key: package},
                )

        if action_type == "schedule_once":
            task_name = str(raw_action.get("task_name") or "").strip()
            command = str(raw_action.get("command") or "").strip()
            time_value = cls._normalize_time(str(raw_action.get("time") or ""))
            if task_name and command and time_value:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Schedule {command} at {time_value}",
                    parameters={
                        "task_name": task_name,
                        "command": command,
                        "time": time_value,
                    },
                )

        if action_type == "terminate_process":
            try:
                pid = int(raw_action.get("pid"))
            except (TypeError, ValueError):
                pid = 0
            if pid > 0:
                termination_plan = cls._plan_process_termination(
                    "Ollama process termination request",
                    pid,
                )
                return termination_plan.actions[0] if termination_plan.actions else None

        if action_type == "add_startup_entry":
            name = str(raw_action.get("name") or "").strip()
            command = str(raw_action.get("command") or "").strip()
            if name and command:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Add startup entry: {name}",
                    parameters={"name": name, "command": command},
                )

        if action_type == "remove_startup_entry":
            name = str(raw_action.get("name") or "").strip()
            if name:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Remove startup entry: {name}",
                    parameters={"name": name},
                )

        if action_type == "service_action":
            service_action = str(raw_action.get("action") or "").strip()
            service = str(raw_action.get("service") or "").strip()
            if service_action in {"start", "stop", "query"} and re.fullmatch(
                r"[A-Za-z0-9_.-]+", service
            ):
                return AssistantAction(
                    action_type=action_type,
                    description=f"{service_action.title()} Windows service: {service}",
                    parameters={"action": service_action, "service": service},
                )

        if action_type == "set_registry_value":
            root = str(raw_action.get("root") or "").strip()
            key_path = str(raw_action.get("key_path") or "").strip()
            value_name = str(raw_action.get("value_name") or "").strip()
            value = str(raw_action.get("value") or "")
            if root in {"HKCU", "HKLM"} and key_path and value_name:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Set registry value {root}\\{key_path}\\{value_name}",
                    parameters={
                        "root": root,
                        "key_path": key_path,
                        "value_name": value_name,
                        "value": value,
                    },
                )

        if action_type == "grant_permission":
            path = cls._safe_path(raw_action.get("path"))
            account = str(raw_action.get("account") or "").strip()
            permission = str(raw_action.get("permission") or "").strip()
            if path is not None and account and permission in {"R", "M", "F"}:
                return AssistantAction(
                    action_type=action_type,
                    description=f"Grant {permission} permission to {account} on {path}",
                    parameters={
                        "path": str(path),
                        "account": account,
                        "permission": permission,
                    },
                )

        if action_type == "install_driver":
            path = cls._safe_path(raw_action.get("inf_path"))
            if path is not None and path.suffix.lower() == ".inf":
                return AssistantAction(
                    action_type=action_type,
                    description=f"Install driver from: {path}",
                    parameters={"inf_path": str(path)},
                )

        return None

    @staticmethod
    def _safe_path(value: object) -> Path | None:
        if not isinstance(value, str) or not value.strip():
            return None

        path = Path(value.strip()).expanduser()
        if not path.is_absolute() or str(path) == path.anchor:
            return None

        return path

    @staticmethod
    def _is_safe_terminal_command(command: str) -> bool:
        from backend.services.terminal_runner import TerminalRunner

        valid, _, _ = TerminalRunner.validate(command)
        return valid

    @classmethod
    def _plan_folder_creation(cls, request: str) -> AssistantPlan:
        base_path = cls._extract_base_path(request)
        folder_names = cls._extract_folder_names(request)
        warnings: list[str] = []

        if base_path is None:
            base_path = Path.home()
            warnings.append(
                "No drive or base folder was detected, so the home folder will be used."
            )

        if not folder_names:
            return AssistantPlan(
                user_request=request,
                summary="Could not detect folder names to create.",
                actions=[],
                warnings=[
                    "Try: create a folder in my D drive named movies.",
                ],
            )

        root_name = folder_names[0]
        child_names = folder_names[1:]
        root_path = base_path / root_name

        actions = [
            AssistantAction(
                action_type="create_directory",
                description=f"Create folder: {root_path}",
                parameters={"path": str(root_path)},
            )
        ]

        for child_name in child_names:
            child_path = root_path / child_name
            actions.append(
                AssistantAction(
                    action_type="create_directory",
                    description=f"Create subfolder: {child_path}",
                    parameters={"path": str(child_path)},
                )
            )

        return AssistantPlan(
            user_request=request,
            summary=f"Create {len(actions)} folder action(s).",
            actions=actions,
            warnings=warnings,
        )

    @classmethod
    def _plan_application_launch(cls, request: str) -> AssistantPlan:
        lowered = request.lower()
        apps = AppLauncher.list_applications()

        for app in apps:
            name = app["name"]

            if name.lower() in lowered:
                action = AssistantAction(
                    action_type="launch_application",
                    description=f"Launch application: {name}",
                    parameters={"name": name},
                )
                return AssistantPlan(
                    user_request=request,
                    summary=f"Launch {name}.",
                    actions=[action],
                    warnings=[],
                )

        return AssistantPlan(
            user_request=request,
            summary="Could not match an allowlisted application.",
            actions=[],
            warnings=[
                "Try: open Notepad, launch Calculator, or start Task Manager.",
            ],
        )

    @classmethod
    def _extract_base_path(cls, request: str) -> Path | None:
        drive_match = cls.DRIVE_PATTERN.search(request)

        if drive_match:
            return Path(f"{drive_match.group(1).upper()}:\\")

        path_match = re.search(
            r"\b(?:in|inside|under)\s+([a-zA-Z]:\\[^\n,.;]*)",
            request,
            re.IGNORECASE,
        )

        if path_match:
            return Path(path_match.group(1).strip().strip('"'))

        return None

    @classmethod
    def _extract_folder_names(cls, request: str) -> list[str]:
        named_match = cls.NAMED_PATTERN.search(request)

        if not named_match:
            return []

        names_text = named_match.group(1)
        names_text = re.sub(
            r"\b(?:inside|within|under)\b.*?\b(?:name(?:d)?|call(?:ed)?)\s+(?:it|them)?",
            ",",
            names_text,
            flags=re.IGNORECASE,
        )
        names_text = re.sub(r"\b\d+\s+more\s+folders?\b", "", names_text, flags=re.IGNORECASE)
        names_text = re.sub(r"\b(?:folder|folders|directory|directories)\b", "", names_text, flags=re.IGNORECASE)
        names_text = names_text.replace(" and ", ",")
        names_text = names_text.replace("/", ",")

        raw_names = [name.strip(" .,:;\"'") for name in names_text.split(",")]
        names: list[str] = []

        for raw_name in raw_names:
            for piece in raw_name.split():
                clean_name = cls._sanitize_folder_name(piece)

                if clean_name and clean_name.lower() not in {"it", "them", "inside"}:
                    names.append(clean_name)

        return cls._dedupe_preserving_order(names)

    @staticmethod
    def _sanitize_folder_name(name: str) -> str:
        return re.sub(r'[<>:"/\\|?*]', "", name).strip()

    @staticmethod
    def _dedupe_preserving_order(names: list[str]) -> list[str]:
        seen: set[str] = set()
        unique_names: list[str] = []

        for name in names:
            key = name.lower()

            if key in seen:
                continue

            seen.add(key)
            unique_names.append(name)

        return unique_names

    @staticmethod
    def _execute_create_directory(action: AssistantAction) -> dict[str, Any]:
        path = Path(str(action.parameters["path"])).expanduser()

        try:
            path.mkdir(parents=True, exist_ok=True)
            return {
                "success": True,
                "message": f"Created or verified folder: {path}",
                "path": str(path),
            }
        except OSError as error:
            return {
                "success": False,
                "message": f"Could not create folder {path}: {error}",
                "path": str(path),
            }

    @staticmethod
    def _execute_launch_application(action: AssistantAction) -> dict[str, Any]:
        return AppLauncher.launch(str(action.parameters["name"]))

    @staticmethod
    def _execute_system_summary() -> dict[str, Any]:
        from backend.services.system_monitor import SystemMonitor

        snapshot = SystemMonitor.get_snapshot()
        battery = snapshot["battery"]

        if battery["available"]:
            battery_text = (
                f"{battery['percent']:.1f}% "
                f"({'charging' if battery['plugged_in'] else 'discharging'})"
            )
        else:
            battery_text = "N/A"

        lines = [
            f"CPU: {snapshot['cpu']:.1f}%",
            f"Memory: {snapshot['memory']:.1f}%",
            f"Disk: {snapshot['disk']:.1f}%",
            f"Battery: {battery_text}",
        ]

        return {
            "success": True,
            "message": "System summary collected.",
            "details": "\n".join(lines),
        }

    @staticmethod
    def _execute_network_check() -> dict[str, Any]:
        from backend.services.network_monitor import NetworkMonitor

        snapshot = NetworkMonitor.get_snapshot()
        interfaces = snapshot["interfaces"]
        active = [item for item in interfaces if item["is_up"]]

        lines = [
            f"Active interfaces: {len(active)}",
            f"Total interfaces: {len(interfaces)}",
        ]

        for interface in active[:5]:
            lines.append(
                f"- {interface['name']}: {interface['addresses']} "
                f"({interface['speed']} Mbps)"
            )

        return {
            "success": True,
            "message": "Network check completed.",
            "details": "\n".join(lines),
        }

    @staticmethod
    def _execute_list_processes() -> dict[str, Any]:
        from backend.services.process_manager import ProcessManager

        processes = ProcessManager.get_processes()[:8]
        lines = [
            f"{item['name']} (PID {item['pid']}): "
            f"CPU {item['cpu']}%, Memory {item['memory']}%"
            for item in processes
        ]

        return {
            "success": True,
            "message": "Running processes collected.",
            "details": "\n".join(lines),
        }

    @staticmethod
    def _execute_list_directory(action: AssistantAction) -> dict[str, Any]:
        from backend.services.file_manager import FileManager

        path = str(action.parameters["path"])
        try:
            entries = FileManager.list_directory(path)
        except (OSError, ValueError) as error:
            return {
                "success": False,
                "message": f"Could not list {path}: {error}",
            }

        lines = [
            f"{'Folder' if item['is_dir'] else 'File'}: {item['name']}"
            for item in entries[:25]
        ]
        if len(entries) > 25:
            lines.append(f"... and {len(entries) - 25} more item(s).")

        return {
            "success": True,
            "message": f"Found {len(entries)} item(s) in {path}.",
            "details": "\n".join(lines),
        }

    @staticmethod
    def _execute_search_files(action: AssistantAction) -> dict[str, Any]:
        from backend.services.file_manager import FileManager

        path = str(action.parameters["path"])
        query = str(action.parameters["query"])
        try:
            entries = FileManager.search(path, query)
        except (OSError, ValueError) as error:
            return {
                "success": False,
                "message": f"Could not search {path}: {error}",
            }

        lines = [str(item["path"]) for item in entries[:25]]
        if len(entries) > 25:
            lines.append(f"... and {len(entries) - 25} more match(es).")

        return {
            "success": True,
            "message": f"Found {len(entries)} match(es) for '{query}'.",
            "details": "\n".join(lines),
        }

    @staticmethod
    def _execute_terminal_command(action: AssistantAction) -> dict[str, Any]:
        from backend.services.terminal_runner import TerminalRunner

        command = str(action.parameters["command"])
        result = TerminalRunner.run(command)
        details = str(result.get("output") or result.get("error") or "").strip()
        return {
            "success": bool(result.get("success")),
            "message": f"Diagnostic command finished: {command}",
            "details": details,
        }

    @staticmethod
    def _execute_extended_action(action: AssistantAction) -> dict[str, Any]:
        """Run a registered capability and convert errors into assistant results."""

        try:
            parameters = action.parameters
            if action.action_type in {
                "recycle_delete",
                "permanent_delete",
                "copy_path",
                "move_path",
                "rename_path",
                "create_text_file",
                "zip_path",
                "extract_zip",
            }:
                from backend.services.file_operations import FileOperations

                file_actions = {
                    "recycle_delete": lambda: FileOperations.recycle_delete(
                        parameters["path"]
                    ),
                    "permanent_delete": lambda: FileOperations.permanent_delete(
                        parameters["path"]
                    ),
                    "copy_path": lambda: FileOperations.copy(
                        parameters["source"], parameters["destination"]
                    ),
                    "move_path": lambda: FileOperations.move(
                        parameters["source"], parameters["destination"]
                    ),
                    "rename_path": lambda: FileOperations.rename(
                        parameters["source"], parameters["new_name"]
                    ),
                    "create_text_file": lambda: FileOperations.create_text_file(
                        parameters["path"], parameters["content"]
                    ),
                    "zip_path": lambda: FileOperations.zip_path(
                        parameters["source"], parameters["archive"]
                    ),
                    "extract_zip": lambda: FileOperations.extract_zip(
                        parameters["archive"], parameters["destination"]
                    ),
                }
                return file_actions[action.action_type]()

            if action.action_type == "write_document":
                from backend.services.document_operations import DocumentOperations

                return DocumentOperations.create_or_replace(
                    parameters["path"],
                    parameters["content"],
                    overwrite=bool(parameters.get("overwrite")),
                )

            if action.action_type in {
                "take_screenshot",
                "set_clipboard",
                "desktop_click",
                "desktop_type_text",
                "power_action",
                "open_path",
            }:
                from backend.services.desktop_operations import DesktopOperations

                desktop_actions = {
                    "take_screenshot": lambda: DesktopOperations.take_screenshot(
                        parameters.get("path")
                    ),
                    "set_clipboard": lambda: DesktopOperations.set_clipboard_text(
                        parameters["text"]
                    ),
                    "desktop_click": lambda: DesktopOperations.click(
                        int(parameters["x"]), int(parameters["y"])
                    ),
                    "desktop_type_text": lambda: DesktopOperations.type_text(
                        parameters["text"]
                    ),
                    "power_action": lambda: DesktopOperations.power(
                        parameters["action"], int(parameters.get("delay_seconds", 30))
                    ),
                    "open_path": lambda: DesktopOperations.open_path(parameters["path"]),
                }
                return desktop_actions[action.action_type]()

            if action.action_type == "terminate_process":
                from backend.services.process_manager import ProcessManager

                return ProcessManager.terminate_process(
                    int(parameters["pid"]),
                    expected_name=str(parameters["expected_name"]),
                    expected_create_time=float(parameters["expected_create_time"]),
                )

            if action.action_type in {"schedule_once", "remove_scheduled_task", "add_startup_entry", "remove_startup_entry"}:
                from backend.services.workflow_manager import WorkflowManager

                workflow_actions = {
                    "schedule_once": lambda: WorkflowManager.schedule_once(
                        parameters["task_name"], parameters["command"], parameters["time"]
                    ),
                    "remove_scheduled_task": lambda: WorkflowManager.remove_task(
                        parameters["task_name"]
                    ),
                    "add_startup_entry": lambda: WorkflowManager.add_startup_entry(
                        parameters["name"], parameters["command"]
                    ),
                    "remove_startup_entry": lambda: WorkflowManager.remove_startup_entry(
                        parameters["name"]
                    ),
                }
                return workflow_actions[action.action_type]()

            if action.action_type in {"pip_package", "winget_package"}:
                from backend.services.package_manager import PackageManager

                if action.action_type == "pip_package":
                    return PackageManager.pip(parameters["action"], parameters["package"])
                return PackageManager.winget(
                    parameters["action"], parameters["package_id"]
                )

            if action.action_type in {
                "service_action",
                "set_registry_value",
                "grant_permission",
                "install_driver",
            }:
                from backend.services.admin_operations import AdminOperations

                admin_actions = {
                    "service_action": lambda: AdminOperations.service(
                        parameters["action"], parameters["service"]
                    ),
                    "set_registry_value": lambda: AdminOperations.set_registry_value(
                        parameters["root"],
                        parameters["key_path"],
                        parameters["value_name"],
                        parameters["value"],
                    ),
                    "grant_permission": lambda: AdminOperations.grant_permission(
                        parameters["path"],
                        parameters["account"],
                        parameters["permission"],
                    ),
                    "install_driver": lambda: AdminOperations.install_driver(
                        parameters["inf_path"]
                    ),
                }
                return admin_actions[action.action_type]()

            return {
                "success": False,
                "message": f"Unknown action type: {action.action_type}",
            }
        except (KeyError, OSError, ValueError, RuntimeError) as error:
            return {"success": False, "message": f"Could not complete action: {error}"}
