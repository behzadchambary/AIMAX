"""Dataset provenance manifests for responsible from-scratch training."""
from __future__ import annotations

import hashlib
from datetime import datetime
import json
from pathlib import Path
from typing import Any

ALLOWED_RIGHTS_BASES = {
    "public-domain",
    "permissive-license",
    "user-owned",
    "explicit-consent",
    "other-reviewed",
}


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _source_files(source: Path) -> list[dict[str, Any]]:
    if source.is_file():
        paths = [source]
    elif source.is_dir():
        paths = sorted(
            item for item in source.rglob("*")
            if item.is_file() and item.suffix.lower() in {".txt", ".md"}
        )
    else:
        raise FileNotFoundError(source)
    return [
        {"name": item.name, "size_bytes": item.stat().st_size, "sha256": sha256_file(item)}
        for item in paths
    ]


def create_manifest(
    corpus_path: str | Path,
    source: str | Path,
    *,
    rights_basis: str,
    rights_reference: str,
    source_description: str,
    languages: list[str],
    rights_review: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Create metadata; caller must verify the declared rights before training."""
    corpus = Path(corpus_path)
    if not corpus.is_file():
        raise FileNotFoundError(corpus)
    if rights_basis not in ALLOWED_RIGHTS_BASES:
        raise ValueError(f"rights_basis must be one of: {', '.join(sorted(ALLOWED_RIGHTS_BASES))}")
    if not rights_reference.strip() or not source_description.strip():
        raise ValueError("rights_reference and source_description are required.")
    if rights_basis == "other-reviewed":
        required_review = ("reviewer", "reviewed_at", "scope")
        if not isinstance(rights_review, dict) or any(not str(rights_review.get(key, "")).strip() for key in required_review):
            raise ValueError("other-reviewed requires reviewer, reviewed_at, and scope review metadata.")
        if rights_review.get("status") != "approved":
            raise ValueError("other-reviewed requires an explicit approved human review status.")
        try:
            review_time = datetime.fromisoformat(str(rights_review["reviewed_at"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("rights review timestamp must be ISO-8601.") from exc
        if review_time.tzinfo is None:
            raise ValueError("rights review timestamp must include a timezone.")
    normalized_languages = sorted({item.strip().lower() for item in languages if item.strip()})
    if not normalized_languages:
        raise ValueError("At least one language label is required.")
    return {
        "format": "titan-corpus-manifest-v1",
        "corpus": {
            "name": corpus.name,
            "size_bytes": corpus.stat().st_size,
            "sha256": sha256_file(corpus),
        },
        "source_description": source_description.strip(),
        "source_files": _source_files(Path(source)),
        "rights": {
            "basis": rights_basis,
            "reference": rights_reference.strip(),
            "human_review_required": rights_basis == "other-reviewed",
            "review": rights_review if rights_basis == "other-reviewed" else None,
        },
        "languages": normalized_languages,
    }


def write_manifest(manifest: dict[str, Any], destination: str | Path) -> None:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def validate_manifest(corpus_path: str | Path, manifest_path: str | Path) -> dict[str, Any]:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("format") != "titan-corpus-manifest-v1":
        raise ValueError("Unsupported corpus manifest format.")
    rights = manifest.get("rights", {})
    if rights.get("basis") not in ALLOWED_RIGHTS_BASES or not rights.get("reference"):
        raise ValueError("Corpus rights metadata is missing or invalid.")
    if rights.get("basis") == "other-reviewed":
        review = rights.get("review")
        if rights.get("human_review_required") is not True or not isinstance(review, dict):
            raise ValueError("This corpus requires a documented human rights review.")
        if review.get("status") != "approved" or any(not str(review.get(key, "")).strip() for key in ("reviewer", "reviewed_at", "scope")):
            raise ValueError("The human rights review must include approved status, reviewer, date, and scope.")
        try:
            review_time = datetime.fromisoformat(str(review["reviewed_at"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("The human rights review timestamp must be ISO-8601.") from exc
        if review_time.tzinfo is None:
            raise ValueError("The human rights review timestamp must include a timezone.")
    corpus = manifest.get("corpus", {})
    path = Path(corpus_path)
    if corpus.get("size_bytes") != path.stat().st_size:
        raise ValueError("Corpus size does not match its provenance manifest.")
    if corpus.get("sha256") != sha256_file(path):
        raise ValueError("Corpus checksum does not match its provenance manifest.")
    if not manifest.get("source_files") or not manifest.get("languages"):
        raise ValueError("Manifest must include source files and language labels.")
    return manifest
