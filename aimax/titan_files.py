"""Safe text extraction for user-owned AIMAX files.

This module extracts text for TITAN analysis; it does not execute uploaded code,
macros, embedded scripts, or external links.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

MAX_EXTRACT_BYTES = 20 * 1024 * 1024
MAX_EXTRACT_CHARS = 100_000


class UnsupportedFileType(ValueError):
    pass


def extract_text(filename: str, content_type: str, data: bytes) -> dict:
    if not isinstance(data, bytes) or len(data) > MAX_EXTRACT_BYTES:
        raise ValueError("File is too large for text analysis.")
    suffix = Path(filename or "").suffix.lower()
    text = ""
    if suffix in {".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".html",
                  ".css", ".json", ".xml", ".yaml", ".yml", ".toml", ".ini",
                  ".sql", ".sh", ".bat", ".log", ".csv", ".java", ".kt", ".go", ".rs",
                  ".php", ".rb", ".c", ".h", ".cpp", ".cs", ".swift", ".dart",
                  ".vue", ".svelte"}:
        text = _decode_text(data)
        if suffix == ".csv":
            text = _normalize_csv(text)
    elif suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data), strict=False)
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages[:200])
    elif suffix == ".docx":
        from docx import Document
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text]
        for table in doc.tables:
            parts.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        text = "\n".join(parts)
    elif suffix == ".xlsx":
        from openpyxl import load_workbook
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        parts = []
        for sheet in workbook.worksheets[:30]:
            parts.append(f"[Sheet: {sheet.title}]")
            for row in sheet.iter_rows(values_only=True):
                values = ["" if value is None else str(value) for value in row]
                if any(values):
                    parts.append(" | ".join(values))
        text = "\n".join(parts)
        workbook.close()
    elif suffix == ".pptx":
        from pptx import Presentation
        deck = Presentation(io.BytesIO(data))
        parts = []
        for number, slide in enumerate(deck.slides[:150], 1):
            parts.append(f"[Slide {number}]")
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False) and shape.text.strip():
                    parts.append(shape.text.strip())
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    else:
        raise UnsupportedFileType("This file type is not supported for text extraction yet.")
    text = text.replace("\x00", "").strip()
    if not text:
        raise ValueError("No readable text was found in this file.")
    truncated = len(text) > MAX_EXTRACT_CHARS
    return {
        "text": text[:MAX_EXTRACT_CHARS],
        "characters": len(text),
        "truncated": truncated,
        "format": suffix.lstrip(".") or "text",
    }


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1256", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _normalize_csv(text: str) -> str:
    try:
        rows = list(csv.reader(io.StringIO(text)))[:5000]
        return "\n".join(" | ".join(row) for row in rows)
    except csv.Error:
        return text
