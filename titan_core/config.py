"""Configuration for TITAN's first from-scratch language model."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = 256
    block_size: int = 256
    n_layer: int = 4
    n_head: int = 4
    n_embd: int = 256
    dropout: float = 0.1

    def __post_init__(self) -> None:
        if self.vocab_size != 256:
            raise ValueError("The initial TITAN byte tokenizer has exactly 256 tokens.")
        if self.block_size < 8:
            raise ValueError("block_size must be at least 8.")
        if self.n_layer < 1:
            raise ValueError("n_layer must be positive.")
        if self.n_head < 1 or self.n_embd % self.n_head:
            raise ValueError("n_embd must be divisible by n_head.")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be in [0, 1).")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "ModelConfig":
        allowed = {key: value[key] for key in cls.__dataclass_fields__ if key in value}
        return cls(**allowed)
