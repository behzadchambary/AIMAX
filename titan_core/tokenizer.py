"""A deterministic UTF-8 byte tokenizer built from scratch.

Every byte is one token. This avoids pretrained vocabularies and supports
Persian, Arabic, Latin, emoji, code, and arbitrary UTF-8 text without an
external tokenizer dependency. It is intentionally a bootstrap tokenizer:
Stage 1 prioritizes correctness and reproducibility over sequence efficiency.
"""
from __future__ import annotations

from collections.abc import Iterable


class ByteTokenizer:
    vocab_size = 256

    def encode(self, text: str) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be str")
        return list(text.encode("utf-8"))

    def decode(self, token_ids: Iterable[int]) -> str:
        data = bytearray()
        for token_id in token_ids:
            value = int(token_id)
            if not 0 <= value < self.vocab_size:
                raise ValueError(f"token id out of range: {value}")
            data.append(value)
        return bytes(data).decode("utf-8", errors="replace")

    def encode_to_bytes(self, text: str) -> bytes:
        return text.encode("utf-8")

    def decode_bytes(self, data: bytes) -> str:
        return data.decode("utf-8", errors="replace")
