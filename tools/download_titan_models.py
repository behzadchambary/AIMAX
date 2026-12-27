#!/usr/bin/env python3
"""Download public model artifacts into AIMAX's local model volume.

This fetches model files only. Inference is performed offline by TITAN.
No API key or remote inference endpoint is used. Gated repositories are not
supported by this no-token workflow.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = {"text", "vision", "whisper", "tts", "image", "music"}


def main():
    parser = argparse.ArgumentParser(description="Provision local AIMAX TITAN model files")
    parser.add_argument("--role", required=True, choices=sorted(ROLES))
    parser.add_argument("--repo-id", required=True, help="Public Hugging Face model repository ID")
    parser.add_argument("--revision", default="main")
    parser.add_argument("--include", action="append", default=None, help="Optional file glob to download; repeat for multiple globs")
    parser.add_argument("--destination", default=None, help="Defaults to ./models/<role>")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo_id):
        parser.error("--repo-id must be an owner/repository identifier")
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", args.revision):
        parser.error("--revision contains unsupported characters")
    default_destination = (ROOT / "models" / "hf-cache" / "hub") if args.role == "music" else (ROOT / "models" / args.role)
    destination = Path(args.destination or default_destination).expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        parser.error("Install requirements-titan-gpu.txt first.")
    print(f"Downloading model files for role={args.role} into {destination}")
    try:
        if args.role == "music":
            snapshot_download(repo_id=args.repo_id, revision=args.revision,
                              cache_dir=str(destination), token=False)
        else:
            include = args.include
            if include is None and args.role == "text":
                include = ["*Q4_K_M.gguf"]
            snapshot_download(repo_id=args.repo_id, revision=args.revision,
                              local_dir=str(destination), allow_patterns=include, token=False)
    except Exception as exc:
        parser.error(f"Model download failed. Check repository visibility, license and disk space: {exc}")
    print("Model files downloaded. Review the model license and run the local model smoke tests before enabling the role.")


if __name__ == "__main__":
    main()
