"""Prepare and verify provenance for paired local image/audio/video chat data."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .bpe_tokenizer import BPETokenizer
from .provenance import create_manifest, sha256_file, validate_manifest, write_manifest


def build_multimodal_manifest(data_path: str | Path, *, rights_basis: str,
                              rights_reference: str, source_description: str,
                              languages: list[str], tokenizer_path: str | Path | None = None,
                              rights_review: dict[str, str] | None = None) -> dict[str, Any]:
    data = Path(data_path).resolve()
    base = data.parent
    rows = [json.loads(line) for line in data.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError("Multimodal dataset is empty.")
    assets = {}
    for index, row in enumerate(rows, 1):
        if row.get("kind") not in {"image", "audio", "video"} or row.get("language") not in {"fa", "en"}:
            raise ValueError(f"Invalid modality/language at JSONL line {index}.")
        media = Path(row.get("path", ""))
        if not media.is_absolute():
            media = base / media
        media = media.resolve()
        if not media.is_relative_to(base):
            raise ValueError(f"Media path escapes dataset directory at line {index}.")
        if not media.is_file():
            raise FileNotFoundError(media)
        assets[str(media.relative_to(base))] = {
            "size_bytes": media.stat().st_size,
            "sha256": sha256_file(media),
        }
    manifest = create_manifest(
        data, data, rights_basis=rights_basis, rights_reference=rights_reference,
        source_description=source_description, languages=languages, rights_review=rights_review,
    )
    if tokenizer_path is not None:
        tokenizer_file = Path(tokenizer_path).resolve()
        tokenizer = BPETokenizer.load(tokenizer_file)
        manifest["tokenizer"] = {
            "format": "titan-bpe-v1", "name": tokenizer_file.name,
            "sha256": sha256_file(tokenizer_file), "vocab_size": tokenizer.vocab_size,
        }
    manifest["multimodal_assets"] = assets
    manifest["multimodal_format"] = "titan-paired-media-v1"
    return manifest


def validate_multimodal_manifest(data_path: str | Path, manifest_path: str | Path) -> dict[str, Any]:
    manifest = validate_manifest(data_path, manifest_path)
    if manifest.get("multimodal_format") != "titan-paired-media-v1":
        raise ValueError("Missing multimodal asset provenance.")
    base = Path(data_path).resolve().parent
    assets = manifest.get("multimodal_assets")
    if not isinstance(assets, dict) or not assets:
        raise ValueError("Multimodal manifest must list media assets.")
    for relative, metadata in assets.items():
        path = (base / relative).resolve()
        if not path.is_relative_to(base) or not path.is_file():
            raise ValueError(f"Missing or unsafe media asset: {relative}")
        if path.stat().st_size != metadata.get("size_bytes") or sha256_file(path) != metadata.get("sha256"):
            raise ValueError(f"Media asset changed since manifest creation: {relative}")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True)
    parser.add_argument("--manifest-output", default=None)
    parser.add_argument("--tokenizer", default=None, help="Optional learned TITAN BPE tokenizer JSON")
    parser.add_argument("--rights-basis", required=True,
                        choices=["public-domain", "permissive-license", "user-owned", "explicit-consent", "other-reviewed"])
    parser.add_argument("--rights-reference", required=True)
    parser.add_argument("--source-description", required=True)
    parser.add_argument("--languages", default="fa,en")
    parser.add_argument("--rights-review-status", choices=["approved"], default=None)
    parser.add_argument("--rights-reviewer", default=None)
    parser.add_argument("--rights-reviewed-at", default=None)
    parser.add_argument("--rights-review-scope", default=None)
    args = parser.parse_args()
    review = None
    if args.rights_basis == "other-reviewed":
        review = {
            "status": args.rights_review_status or "", "reviewer": args.rights_reviewer or "",
            "reviewed_at": args.rights_reviewed_at or "", "scope": args.rights_review_scope or "",
        }
    manifest = build_multimodal_manifest(
        args.data, rights_basis=args.rights_basis, rights_reference=args.rights_reference,
        source_description=args.source_description, languages=args.languages.split(","),
        tokenizer_path=args.tokenizer, rights_review=review,
    )
    output = args.manifest_output or f"{args.data}.manifest.json"
    write_manifest(manifest, output)
    print(f"multimodal_manifest={output} assets={len(manifest['multimodal_assets'])}")


if __name__ == "__main__":
    main()
