"""Prepare local UTF-8 text and write a dataset-rights provenance manifest."""
from __future__ import annotations

import argparse

from .data import prepare_corpus
from .provenance import create_manifest, write_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="A UTF-8 text file or directory")
    parser.add_argument("--output", default="data/titan-corpus.bin")
    parser.add_argument("--manifest-output", default=None)
    parser.add_argument(
        "--rights-basis", required=True,
        choices=["public-domain", "permissive-license", "user-owned", "explicit-consent", "other-reviewed"],
    )
    parser.add_argument("--rights-reference", required=True, help="License URL, consent record, or review reference")
    parser.add_argument("--source-description", required=True)
    parser.add_argument("--languages", default="fa,en", help="Comma-separated language labels")
    parser.add_argument("--rights-review-status", choices=["approved"], default=None, help="Explicit approval after completed human review")
    parser.add_argument("--rights-reviewer", default=None, help="Human reviewer for other-reviewed datasets")
    parser.add_argument("--rights-reviewed-at", default=None, help="ISO-8601 review timestamp")
    parser.add_argument("--rights-review-scope", default=None, help="Scope of the completed human rights review")
    args = parser.parse_args()
    size = prepare_corpus(args.source, args.output)
    review = None
    if args.rights_basis == "other-reviewed":
        review = {
            "status": args.rights_review_status or "", "reviewer": args.rights_reviewer or "",
            "reviewed_at": args.rights_reviewed_at or "", "scope": args.rights_review_scope or "",
        }
    manifest = create_manifest(
        args.output, args.source,
        rights_basis=args.rights_basis,
        rights_reference=args.rights_reference,
        source_description=args.source_description,
        languages=args.languages.split(","),
        rights_review=review,
    )
    manifest_path = args.manifest_output or f"{args.output}.manifest.json"
    write_manifest(manifest, manifest_path)
    print(f"corpus_ready path={args.output} bytes={size}")
    print(f"provenance_manifest={manifest_path}")


if __name__ == "__main__":
    main()
