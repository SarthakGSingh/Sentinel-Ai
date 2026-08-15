"""Desktop, clipboard, screenshot, and power operations for Sentinel."""

from __future__ import annotations

import ctypes
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any


class DesktopOperations:
    """Windows desktop actions that require an explicit confirmed plan."""

    @staticmethod
    def open_path(path_value: str | Path) -> dict[str, Any]:
        path = Path(path_value).expanduser().resolve()
        if not path.exists():
            return {"success": False, "message": f"Path does not exist: {path}"}
        if os.name != "nt":
            return {"success": False, "message": "Opening arbitrary paths is Windows-only."}
        os.startfile(str(path))
        return {"success": True, "message": f"Opened: {path}"}

    @staticmethod
    def take_screenshot(path_value: str | Path | None = None) -> dict[str, Any]:
        try:
            from PIL import ImageGrab
        except ImportError:
            return {"success": False, "message": "Screenshot support is unavailable."}

        if path_value is None:
            path = Path.home() / "Pictures" / (
                f"sentinel-screenshot-{datetime.now():%Y%m%d-%H%M%S}.png"
            )
        else:
            path = Path(path_value).expanduser().resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        image = ImageGrab.grab(all_screens=True)
        image.save(path)
        return {"success": True, "message": f"Screenshot saved to: {path}"}

    @staticmethod
    def set_clipboard_text(text: str) -> dict[str, Any]:
        if os.name != "nt":
            return {"success": False, "message": "Clipboard writing is Windows-only."}
        if not text:
            return {"success": False, "message": "Clipboard text cannot be empty."}

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        if not user32.OpenClipboard(None):
            return {"success": False, "message": "Could not open the clipboard."}
        try:
            user32.EmptyClipboard()
            encoded = (text + "\0").encode("utf-16-le")
            handle = kernel32.GlobalAlloc(0x0002, len(encoded))
            if not handle:
                return {"success": False, "message": "Could not allocate clipboard memory."}
            pointer = kernel32.GlobalLock(handle)
            ctypes.memmove(pointer, encoded, len(encoded))
            kernel32.GlobalUnlock(handle)
            if not user32.SetClipboardData(13, handle):
                kernel32.GlobalFree(handle)
                return {"success": False, "message": "Could not set clipboard text."}
        finally:
            user32.CloseClipboard()
        return {"success": True, "message": "Copied text to the clipboard."}

    @staticmethod
    def click(x: int, y: int) -> dict[str, Any]:
        if os.name != "nt":
            return {"success": False, "message": "Mouse control is Windows-only."}
        user32 = ctypes.windll.user32
        user32.SetCursorPos(int(x), int(y))
        user32.mouse_event(0x0002, 0, 0, 0, 0)
        user32.mouse_event(0x0004, 0, 0, 0, 0)
        return {"success": True, "message": f"Clicked at {x}, {y}."}

    @classmethod
    def type_text(cls, text: str) -> dict[str, Any]:
        clipboard_result = cls.set_clipboard_text(text)
        if not clipboard_result["success"]:
            return clipboard_result
        user32 = ctypes.windll.user32
        user32.keybd_event(0x11, 0, 0, 0)  # Ctrl down
        user32.keybd_event(0x56, 0, 0, 0)  # V down
        user32.keybd_event(0x56, 0, 0x0002, 0)
        user32.keybd_event(0x11, 0, 0x0002, 0)
        return {"success": True, "message": "Typed text into the focused application."}

    @staticmethod
    def power(action: str, delay_seconds: int = 30) -> dict[str, Any]:
        if os.name != "nt":
            return {"success": False, "message": "Power actions are Windows-only."}
        if action == "lock":
            result = ctypes.windll.user32.LockWorkStation()
            return {
                "success": bool(result),
                "message": "Windows was locked." if result else "Could not lock Windows.",
            }
        if action == "sleep":
            result = ctypes.windll.powrprof.SetSuspendState(False, False, False)
            return {
                "success": bool(result),
                "message": "Sleep request sent." if result else "Could not request sleep.",
            }
        if action in {"shutdown", "restart"}:
            flag = "/s" if action == "shutdown" else "/r"
            subprocess.Popen(["shutdown.exe", flag, "/t", str(max(0, delay_seconds))])
            return {
                "success": True,
                "message": f"{action.title()} scheduled in {max(0, delay_seconds)} seconds.",
            }
        if action == "cancel_shutdown":
            completed = subprocess.run(["shutdown.exe", "/a"], capture_output=True, text=True)
            return {
                "success": completed.returncode == 0,
                "message": "Cancelled pending shutdown." if completed.returncode == 0 else completed.stderr.strip(),
            }
        return {"success": False, "message": f"Unknown power action: {action}"}
