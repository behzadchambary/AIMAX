"""Audit local Persian/English text corpora before training."""
from __future__ import annotations

import argparse
import json
import re
import statistics
import unicodedata
from collections import Counter
from pathlib import Path


def audit_corpus(source: str | Path) -> dict:
    root = Path(source)
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".txt", ".md"}) if root.is_dir() else [root]
    if not files or any(not p.is_file() for p in files):
        raise FileNotFoundError(root)
    lines = []
    file_reports = []
    total_chars = 0
    for path in files:
        text = path.read_text(encoding="utf-8", errors="strict")
        total_chars += len(text)
        local_lines = [line.strip() for line in text.splitlines() if line.strip()]
        lines.extend(local_lines)
        file_reports.append({"name": path.name, "characters": len(text), "nonempty_lines": len(local_lines)})
    normalized = [unicodedata.normalize("NFKC", line).casefold() for line in lines]
    counts = Counter(normalized)
    duplicate_lines = sum(count - 1 for count in counts.values() if count > 1)
    fa_chars = en_chars = digit_chars = replacement_chars = 0
    for char in "\n".join(lines):
        code = ord(char)
        if 0x0600 <= code <= 0x06FF or 0x0750 <= code <= 0x077F or 0x08A0 <= code <= 0x08FF:
            fa_chars += 1
        elif ("a" <= char.lower() <= "z"):
            en_chars += 1
        if char.isdigit():
            digit_chars += 1
        if char == "\ufffd":
            replacement_chars += 1
    visible = max(1, fa_chars + en_chars)
    lengths = [len(line) for line in lines]
    warnings = []
    if not lines:
        warnings.append("No non-empty text lines were found.")
    if duplicate_lines / max(1, len(lines)) > 0.1:
        warnings.append("More than 10% of non-empty lines are duplicates; review repetition and leakage.")
    if fa_chars / visible < 0.1:
        warnings.append("Persian/Arabic-script characters are below 10% of alphabetic script characters.")
    if en_chars / visible < 0.1:
        warnings.append("English Latin characters are below 10% of alphabetic script characters.")
    if replacement_chars:
        warnings.append("Unicode replacement characters were found; inspect source encoding before training.")
    return {
        "format": "titan-corpus-audit-v1",
        "file_count": len(files),
        "total_characters": total_chars,
        "nonempty_line_count": len(lines),
        "duplicate_line_count": duplicate_lines,
        "duplicate_line_ratio": duplicate_lines / max(1, len(lines)),
        "script_characters": {"persian_arabic": fa_chars, "latin_english": en_chars},
        "digit_characters": digit_chars,
        "replacement_characters": replacement_chars,
        "line_length": {"min": min(lengths, default=0), "median": statistics.median(lengths) if lengths else 0, "max": max(lengths, default=0)},
        "files": file_reports,
        "warnings": warnings,
        "note": "Script counts are approximate and do not prove language identity, factual quality, licensing, or privacy clearance.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="UTF-8 text file or directory of .txt/.md files")
    parser.add_argument("--output", default=None, help="Optional JSON report path")
    args = parser.parse_args()
    report = audit_corpus(args.source)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()