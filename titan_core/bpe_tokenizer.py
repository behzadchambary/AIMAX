"""Trainable byte-pair tokenizer learned from the supplied local corpus."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Iterable


class BPETokenizer:
    def __init__(self, merges: list[tuple[int, int]] | None = None):
        self.merges = list(merges or [])
        self.vocab: list[bytes] = [bytes([index]) for index in range(256)]
        for left, right in self.merges:
            if not (0 <= left < len(self.vocab) and 0 <= right < len(self.vocab)):
                raise ValueError("BPE merge references a token that does not exist yet.")
            self.vocab.append(self.vocab[left] + self.vocab[right])

    @property
    def vocab_size(self) -> int:
        return len(self.vocab)

    @classmethod
    def train(cls, texts: Iterable[str], vocab_size: int = 1024, min_frequency: int = 2):
        if not 256 <= vocab_size <= 65535:
            raise ValueError("BPE vocab_size must be between 256 and 65535.")
        if min_frequency < 2:
            raise ValueError("min_frequency must be at least 2.")
        sequences: Counter[tuple[int, ...]] = Counter()
        for text in texts:
            if text:
                for unit in re.findall(r"\s+|\S+", text):
                    sequences[tuple(unit.encode("utf-8"))] += 1
        if not sequences:
            raise ValueError("At least one non-empty training document is required.")
        merges: list[tuple[int, int]] = []
        while 256 + len(merges) < vocab_size:
            counts: Counter[tuple[int, int]] = Counter()
            for sequence, frequency in sequences.items():
                for pair in zip(sequence, sequence[1:]):
                    counts[pair] += frequency
            if not counts:
                break
            pair, frequency = min(counts.items(), key=lambda item: (-item[1], item[0]))
            if frequency < min_frequency:
                break
            new_id = 256 + len(merges)
            merged_sequences: Counter[tuple[int, ...]] = Counter()
            for sequence, sequence_frequency in sequences.items():
                result, index = [], 0
                while index < len(sequence):
                    if index + 1 < len(sequence) and (sequence[index], sequence[index + 1]) == pair:
                        result.append(new_id)
                        index += 2
                    else:
                        result.append(sequence[index])
                        index += 1
                merged_sequences[tuple(result)] += sequence_frequency
            sequences = merged_sequences
            merges.append(pair)
        return cls(merges)

    def encode(self, text: str) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be str")
        encoded: list[int] = []
        for unit in re.findall(r"\s+|\S+", text):
            tokens = list(unit.encode("utf-8"))
            for merge_index, pair in enumerate(self.merges):
                new_id = 256 + merge_index
                result, index = [], 0
                while index < len(tokens):
                    if index + 1 < len(tokens) and (tokens[index], tokens[index + 1]) == pair:
                        result.append(new_id)
                        index += 2
                    else:
                        result.append(tokens[index])
                        index += 1
                tokens = result
            encoded.extend(tokens)
        return encoded

    def decode(self, token_ids: Iterable[int]) -> str:
        data = bytearray()
        for token_id in token_ids:
            index = int(token_id)
            if not 0 <= index < self.vocab_size:
                raise ValueError(f"token id out of range: {index}")
            data.extend(self.vocab[index])
        return bytes(data).decode("utf-8", errors="replace")

    def to_dict(self) -> dict:
        return {"format": "titan-bpe-v1", "merges": [list(pair) for pair in self.merges]}

    @classmethod
    def from_dict(cls, value: dict) -> "BPETokenizer":
        if value.get("format") != "titan-bpe-v1" or not isinstance(value.get("merges"), list):
            raise ValueError("Unsupported BPE tokenizer format.")
        return cls([tuple(pair) for pair in value["merges"]])

    def save(self, path: str | Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(self.to_dict(), separators=(",", ":")) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "BPETokenizer":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def tokenizer_from_checkpoint(checkpoint: dict):
    payload = checkpoint.get("tokenizer")
    if payload is None:
        from .tokenizer import ByteTokenizer
        return ByteTokenizer()
    return BPETokenizer.from_dict(payload)
