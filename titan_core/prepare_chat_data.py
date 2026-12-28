"""Create a rights/checksum manifest for a local JSONL chat dataset."""
from __future__ import annotations

import argparse
from pathlib import Path

from .provenance import create_manifest, write_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="JSONL file with messages arrays")
    parser.add_argument("--manifest-output", default=None)
    parser.add_argument("--rights-basis", required=True,
                        choices=["public-domain", "permissive-license", "user-owned", "explicit-consent", "other-reviewed"])
    parser.add_argument("--rights-reference", required=True)
    parser.add_argument("--source-description", required=True)
    parser.add_argument("--languages", default="fa,en")
    args = parser.parse_args()
    data = Path(args.data)
    manifest = create_manifest(
        data, data, rights_basis=args.rights_basis,
        rights_reference=args.rights_reference,
        source_description=args.source_description,
        languages=args.languages.split(","),
    )
    output = args.manifest_output or f"{data}.manifest.json"
    write_manifest(manifest, output)
    print(f"chat_dataset={data} bytes={data.stat().st_size}")
    print(f"provenance_manifest={output}")


if __name__ == "__main__":
    main()
