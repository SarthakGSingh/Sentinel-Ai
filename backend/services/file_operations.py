"""Confirmed file-system actions for Sentinel's OS automation layer."""

from __future__ import annotations

import ctypes
import os
import shutil
import zipfile
from pathlib import Path
from typing import Any


class FileOperations:
    """Perform file actions only after the assistant has shown a plan."""

    @classmethod
    def recycle_delete(cls, path_value: str | Path) -> dict[str, Any]:
        path = cls._existing_path(path_value)
        if os.name != "nt":
            return {
                "success": False,
                "message": "Recycle Bin deletion is available on Windows only.",
            }

        class ShFileOperation(ctypes.Structure):
            _fields_ = [
                ("hwnd", ctypes.c_void_p),
                ("wFunc", ctypes.c_uint),
                ("pFrom", ctypes.c_wchar_p),
                ("pTo", ctypes.c_wchar_p),
                ("fFlags", ctypes.c_ushort),
                ("fAnyOperationsAborted", ctypes.c_bool),
                ("hNameMappings", ctypes.c_void_p),
                ("lpszProgressTitle", ctypes.c_wchar_p),
            ]

        operation = ShFileOperation()
        operation.wFunc = 3  # FO_DELETE
        operation.pFrom = f"{path}\0\0"
        operation.fFlags = 0x0040 | 0x0010  # FOF_ALLOWUNDO | FOF_NOCONFIRMATION

        result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
        if result != 0 or operation.fAnyOperationsAborted:
            return {
                "success": False,
                "message": f"Could not move {path} to the Recycle Bin.",
            }

        return {"success": True, "message": f"Moved to Recycle Bin: {path}"}

    @classmethod
    def permanent_delete(cls, path_value: str | Path) -> dict[str, Any]:
        path = cls._existing_path(path_value)
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        return {"success": True, "message": f"Permanently deleted: {path}"}

    @classmethod
    def copy(cls, source_value: str | Path, destination_value: str | Path) -> dict[str, Any]:
        source = cls._existing_path(source_value)
        destination = cls._destination_path(destination_value, source.name)
        if source.is_dir():
            shutil.copytree(source, destination)
        else:
            shutil.copy2(source, destination)
        return {"success": True, "message": f"Copied {source} to {destination}"}

    @classmethod
    def move(cls, source_value: str | Path, destination_value: str | Path) -> dict[str, Any]:
        source = cls._existing_path(source_value)
        destination = cls._destination_path(destination_value, source.name)
        shutil.move(str(source), str(destination))
        return {"success": True, "message": f"Moved {source} to {destination}"}

    @classmethod
    def rename(cls, source_value: str | Path, new_name: str) -> dict[str, Any]:
        source = cls._existing_path(source_value)
        if not new_name or any(character in new_name for character in '<>:"/\\|?*'):
            raise ValueError("The new file or folder name is invalid.")
        destination = source.with_name(new_name)
        if destination.exists():
            raise FileExistsError(f"{destination} already exists.")
        source.rename(destination)
        return {"success": True, "message": f"Renamed to: {destination}"}

    @classmethod
    def create_text_file(
        cls,
        path_value: str | Path,
        content: str,
        *,
        overwrite: bool = False,
    ) -> dict[str, Any]:
        path = cls._new_path(path_value)
        if path.exists() and not overwrite:
            raise FileExistsError(f"{path} already exists.")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {"success": True, "message": f"Created text file: {path}"}

    @classmethod
    def zip_path(cls, source_value: str | Path, archive_value: str | Path) -> dict[str, Any]:
        source = cls._existing_path(source_value)
        archive = cls._new_path(archive_value)
        if archive.suffix.lower() != ".zip":
            archive = archive.with_suffix(".zip")
        archive.parent.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as output:
            if source.is_file():
                output.write(source, source.name)
            else:
                for item in source.rglob("*"):
                    if item.is_file():
                        output.write(item, item.relative_to(source.parent))

        return {"success": True, "message": f"Created archive: {archive}"}

    @classmethod
    def extract_zip(cls, archive_value: str | Path, destination_value: str | Path) -> dict[str, Any]:
        archive = cls._existing_path(archive_value)
        if archive.suffix.lower() != ".zip":
            raise ValueError("Sentinel can extract ZIP archives only.")
        destination = cls._new_path(destination_value)
        destination.mkdir(parents=True, exist_ok=True)
        resolved_destination = destination.resolve()

        with zipfile.ZipFile(archive, "r") as input_file:
            for member in input_file.infolist():
                target = (destination / member.filename).resolve()
                if not target.is_relative_to(resolved_destination):
                    raise ValueError("Archive contains an unsafe path.")
            input_file.extractall(destination)

        return {"success": True, "message": f"Extracted archive to: {destination}"}

    @staticmethod
    def _existing_path(value: str | Path) -> Path:
        path = Path(value).expanduser().resolve()
        FileOperations._assert_not_root(path)
        if not path.exists():
            raise FileNotFoundError(f"{path} does not exist.")
        return path

    @staticmethod
    def _new_path(value: str | Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            raise ValueError("Use an absolute Windows path.")
        path = path.resolve()
        FileOperations._assert_not_root(path)
        return path

    @classmethod
    def _destination_path(cls, value: str | Path, source_name: str) -> Path:
        destination = cls._new_path(value)
        if destination.exists() and destination.is_dir():
            destination = destination / source_name
        if destination.exists():
            raise FileExistsError(f"{destination} already exists.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        return destination

    @staticmethod
    def _assert_not_root(path: Path) -> None:
        if str(path) == path.anchor:
            raise ValueError("Sentinel will not operate on a drive root.")
