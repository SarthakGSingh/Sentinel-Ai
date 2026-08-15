"""YAML-backed user settings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class SettingsManager:
    """Load and save simple Sentinel AI settings."""

    DEFAULT_SETTINGS = {
        "theme": "dark",
        "refresh_interval_seconds": 5,
        "default_page": "assistant",
        "process_safety_mode": "standard",
    }

    def __init__(self, path: str | Path = "database/settings.yaml") -> None:
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return dict(self.DEFAULT_SETTINGS)

        with self.path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}

        settings = dict(self.DEFAULT_SETTINGS)
        settings.update(data)
        return settings

    def save(self, settings: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        current = dict(self.DEFAULT_SETTINGS)
        current.update(settings)

        with self.path.open("w", encoding="utf-8") as handle:
            yaml.safe_dump(current, handle, sort_keys=True)
