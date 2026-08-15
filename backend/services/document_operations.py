"""Create and overwrite common document formats from confirmed Sentinel plans."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.services.file_operations import FileOperations


class DocumentOperations:
    """Write text, code, DOCX, PDF, XLSX, CSV, and simple image documents."""

    @classmethod
    def create_or_replace(
        cls,
        path_value: str | Path,
        content: str,
        *,
        overwrite: bool,
    ) -> dict[str, Any]:
        path = Path(path_value).expanduser().resolve()
        if not path.is_absolute() or str(path) == path.anchor:
            return {"success": False, "message": "Use a non-root absolute Windows path."}
        if path.exists() and not overwrite:
            return {"success": False, "message": f"{path} already exists."}
        path.parent.mkdir(parents=True, exist_ok=True)

        suffix = path.suffix.lower()
        if suffix == ".docx":
            return cls._write_docx(path, content)
        if suffix == ".pdf":
            return cls._write_pdf(path, content)
        if suffix == ".xlsx":
            return cls._write_xlsx(path, content)
        if suffix in {".png", ".jpg", ".jpeg"}:
            return cls._write_image(path, content)

        return FileOperations.create_text_file(path, content, overwrite=overwrite)

    @staticmethod
    def _write_docx(path: Path, content: str) -> dict[str, Any]:
        from docx import Document

        document = Document()
        for paragraph in content.splitlines() or [""]:
            document.add_paragraph(paragraph)
        document.save(path)
        return {"success": True, "message": f"Created Word document: {path}"}

    @staticmethod
    def _write_pdf(path: Path, content: str) -> dict[str, Any]:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        pdf = canvas.Canvas(str(path), pagesize=A4)
        _, height = A4
        y = height - 54
        for line in content.splitlines() or [""]:
            if y < 54:
                pdf.showPage()
                y = height - 54
            pdf.drawString(54, y, line[:110])
            y -= 16
        pdf.save()
        return {"success": True, "message": f"Created PDF: {path}"}

    @staticmethod
    def _write_xlsx(path: Path, content: str) -> dict[str, Any]:
        from openpyxl import Workbook

        workbook = Workbook()
        sheet = workbook.active
        for row_index, line in enumerate(content.splitlines() or [""], start=1):
            for column_index, value in enumerate(line.split(","), start=1):
                sheet.cell(row=row_index, column=column_index, value=value.strip())
        workbook.save(path)
        return {"success": True, "message": f"Created spreadsheet: {path}"}

    @staticmethod
    def _write_image(path: Path, content: str) -> dict[str, Any]:
        from PIL import Image, ImageDraw

        image = Image.new("RGB", (1280, 720), "#0b1423")
        draw = ImageDraw.Draw(image)
        draw.text((48, 48), content[:500] or "Sentinel image", fill="#eaf2ff")
        image.save(path)
        return {"success": True, "message": f"Created image: {path}"}
