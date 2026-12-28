"""Learn a local BPE vocabulary and encode a corpus into uint16 token IDs."""
from __future__ import annotations

import argparse
import array
import json
import sys
from pathlib import Path

from .bpe_tokenizer import BPETokenizer
from .provenance import create_manifest, sha256_file, write_manifest


def source_documents(source: Path):
    paths = sorted(p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in {".txt", ".md"}) if source.is_dir() else [source]
    if not paths or any(not p.is_file() for p in paths):
        raise FileNotFoundError(source)
    return [(path, path.read_text(encoding="utf-8", errors="strict")) for path in paths]


def prepare(args):
    if sys.byteorder != "little":
        raise RuntimeError("The uint16 corpus writer currently requires a little-endian host.")
    source = Path(args.source)
    docs = source_documents(source)
    tokenizer = BPETokenizer.train((text for _, text in docs), args.vocab_size, args.min_frequency)
    tokenizer.save(args.tokenizer_output)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with output.open("wb") as stream:
        for _, text in docs:
            tokens = array.array("H", tokenizer.encode(text) + tokenizer.encode("\n"))
            stream.write(tokens.tobytes())
            total += len(tokens)
    if total < 2:
        raise ValueError("Encoded BPE corpus is too small.")
    manifest = create_manifest(
        output, source, rights_basis=args.rights_basis,
        rights_reference=args.rights_reference, source_description=args.source_description,
        languages=args.languages.split(","),
    )
    manifest["tokenizer"] = {
        "format": "titan-bpe-v1", "name": Path(args.tokenizer_output).name,
        "sha256": sha256_file(args.tokenizer_output), "vocab_size": tokenizer.vocab_size,
    }
    write_manifest(manifest, args.manifest_output or f"{output}.manifest.json")
    print(f"tokens={total} vocab_size={tokenizer.vocab_size} corpus={output} tokenizer={args.tokenizer_output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", default="data/titan-corpus.u16")
    parser.add_argument("--tokenizer-output", default="data/titan-bpe.json")
    parser.add_argument("--manifest-output", default=None)
    parser.add_argument("--vocab-size", type=int, default=2048)
    parser.add_argument("--min-frequency", type=int, default=2)
    parser.add_argument("--rights-basis", required=True, choices=["public-domain", "permissive-license", "user-owned", "explicit-consent", "other-reviewed"])
    parser.add_argument("--rights-reference", required=True)
    parser.add_argument("--source-description", required=True)
    parser.add_argument("--languages", default="fa,en")
    args = parser.parse_args()
    prepare(args)


if __name__ == "__main__":
    main()
