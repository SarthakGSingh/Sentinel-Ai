"""Read-only file browsing helpers for Sentinel AI."""

from __future__ import annotations

from pathlib import Path
from typing import Any


class FileManager:
    """Provide safe file-system listing and search operations."""

    @staticmethod
    def list_directory(path: str | Path) -> list[dict[str, Any]]:
        root = Path(path).expanduser().resolve()

        if not root.exists():
            raise FileNotFoundError(f"{root} does not exist.")

        if not root.is_dir():
            raise NotADirectoryError(f"{root} is not a directory.")

        entries: list[dict[str, Any]] = []

        for item in root.iterdir():
            try:
                stat = item.stat()
                entries.append(
                    {
                        "name": item.name,
                        "path": str(item),
                        "is_dir": item.is_dir(),
                        "size": stat.st_size if item.is_file() else None,
                        "modified": stat.st_mtime,
                    }
                )
            except OSError:
                continue

        entries.sort(key=lambda entry: (not entry["is_dir"], entry["name"].lower()))
        return entries

    @staticmethod
    def search(path: str | Path, query: str, limit: int = 250) -> list[dict[str, Any]]:
        root = Path(path).expanduser().resolve()
        normalized_query = query.strip().lower()

        if not normalized_query:
            return FileManager.list_directory(root)

        if not root.exists() or not root.is_dir():
            raise NotADirectoryError(f"{root} is not a directory.")

        matches: list[dict[str, Any]] = []

        for item in root.rglob("*"):
            if len(matches) >= limit:
                break

            if normalized_query not in item.name.lower():
                continue

            try:
                stat = item.stat()
                matches.append(
                    {
                        "name": item.name,
                        "path": str(item),
                        "is_dir": item.is_dir(),
                        "size": stat.st_size if item.is_file() else None,
                        "modified": stat.st_mtime,
                    }
                )
            except OSError:
                continue

        return matches
