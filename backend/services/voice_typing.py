"""Windows voice typing integration without an extra speech dependency."""

from __future__ import annotations

import ctypes
import platform


class VoiceTyping:
    """Open the Windows voice-typing overlay for the focused text field."""

    VK_LWIN = 0x5B
    VK_H = 0x48
    KEYEVENTF_KEYUP = 0x0002

    @classmethod
    def start(cls) -> dict[str, str | bool]:
        if platform.system() != "Windows":
            return {
                "success": False,
                "message": "Voice typing is available on Windows only.",
            }

        try:
            user32 = ctypes.windll.user32
            user32.keybd_event(cls.VK_LWIN, 0, 0, 0)
            user32.keybd_event(cls.VK_H, 0, 0, 0)
            user32.keybd_event(cls.VK_H, 0, cls.KEYEVENTF_KEYUP, 0)
            user32.keybd_event(cls.VK_LWIN, 0, cls.KEYEVENTF_KEYUP, 0)
        except OSError as error:
            return {
                "success": False,
                "message": f"Could not start Windows voice typing: {error}",
            }

        return {
            "success": True,
            "message": "Windows voice typing is ready. Speak your command.",
        }
