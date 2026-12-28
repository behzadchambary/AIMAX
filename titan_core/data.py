"""Local corpus preparation and memory-mapped byte-block datasets."""
from __future__ import annotations

import mmap
from pathlib import Path

import torch
from torch.utils.data import Dataset


def prepare_corpus(source: str | Path, destination: str | Path) -> int:
    """Convert UTF-8 text files into a contiguous raw-byte training corpus.

    If source is a directory, all *.txt and *.md files are read in sorted order.
    A newline separates files. No third-party dataset or pretrained tokenizer is
    used. Returns the number of bytes written.
    """
    source_path = Path(source)
    destination_path = Path(destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    if source_path.is_dir():
        inputs = sorted(
            path for path in source_path.rglob("*")
            if path.is_file() and path.suffix.lower() in {".txt", ".md"}
        )
    elif source_path.is_file():
        inputs = [source_path]
    else:
        raise FileNotFoundError(f"Corpus source not found: {source_path}")

    total = 0
    with destination_path.open("wb") as output:
        for path in inputs:
            with path.open("r", encoding="utf-8", errors="strict") as source_file:
                for chunk in iter(lambda: source_file.read(1024 * 1024), ""):
                    encoded = chunk.encode("utf-8")
                    output.write(encoded)
                    total += len(encoded)
            output.write(b"\n")
            total += 1
    if total < 2:
        raise ValueError("Corpus is empty or too small; provide more UTF-8 text.")
    return total


class TokenBlockDataset(Dataset):
    """Random-access next-byte prediction windows backed by a local .bin file."""

    def __init__(self, path: str | Path, block_size: int) -> None:
        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        self.block_size = int(block_size)
        if self.block_size < 2:
            raise ValueError("block_size must be at least 2.")
        self.length = self.path.stat().st_size
        if self.length <= self.block_size:
            raise ValueError("Corpus must contain more bytes than block_size.")
        self._data: torch.Tensor | None = None

    def _tensor(self) -> torch.Tensor:
        if self._data is None:
            self._data = torch.from_file(
                str(self.path), shared=False, size=self.length, dtype=torch.uint8
            )
        return self._data

    def __len__(self) -> int:
        return self.length - self.block_size

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor]:
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        chunk = self._tensor()[index : index + self.block_size + 1].to(torch.long)
        return chunk[:-1], chunk[1:]
