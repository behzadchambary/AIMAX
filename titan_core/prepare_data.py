"""Prepare local UTF-8 text for TITAN stage-one training."""
from __future__ import annotations

import argparse

from .data import prepare_corpus


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="A UTF-8 text file or directory")
    parser.add_argument("--output", default="data/titan-corpus.bin")
    args = parser.parse_args()
    size = prepare_corpus(args.source, args.output)
    print(f"corpus_ready path={args.output} bytes={size}")


if __name__ == "__main__":
    main()
