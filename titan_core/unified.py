"""Unified TITAN model: modality prefixes condition autoregressive text output.

All neural weights are initialized from scratch. Inputs are tensors produced by
local preprocessing; this module does not load external model weights or call
network services. Audio/video decoding and modality-specific generation heads
are separate future training tasks.
"""
from __future__ import annotations

from collections.abc import Mapping

import torch
from torch import nn

from .config import ModelConfig
from .model import TransformerBlock
from .multimodal import ModalityConfig, TitanMultimodalEncoder


class TitanUnifiedModel(nn.Module):
    """One causal Transformer that reads multimodal prefixes and emits text."""

    def __init__(
        self,
        config: ModelConfig | None = None,
        modality_config: ModalityConfig | None = None,
    ) -> None:
        super().__init__()
        self.config = config or ModelConfig()
        if modality_config is None:
            modality_config = ModalityConfig(
                hidden_size=self.config.n_embd,
                dropout=self.config.dropout,
            )
        if modality_config.hidden_size != self.config.n_embd:
            raise ValueError("modality hidden_size must equal language n_embd")
        self.modality_encoder = TitanMultimodalEncoder(modality_config)
        # Materialize the optional text projection before checkpointing so
        # weights_only=True can safely load a fully initialized state dict.
        self.modality_encoder.text_projection.initialize_parameters(
            torch.empty(1, 1, self.config.n_embd)
        )
        self.token_embedding = nn.Embedding(self.config.vocab_size, self.config.n_embd)
        self.position_embedding = nn.Embedding(self.config.block_size, self.config.n_embd)
        self.dropout = nn.Dropout(self.config.dropout)
        self.blocks = nn.Sequential(
            *(TransformerBlock(self.config) for _ in range(self.config.n_layer))
        )
        self.final_norm = nn.LayerNorm(self.config.n_embd)
        self.lm_head = nn.Linear(self.config.n_embd, self.config.vocab_size, bias=False)
        self.lm_head.weight = self.token_embedding.weight

    def _prefix(self, modalities: Mapping[str, torch.Tensor] | None) -> torch.Tensor | None:
        if not modalities:
            return None
        return self.modality_encoder(
            text=modalities.get("text"),
            images=modalities.get("images"),
            audio_features=modalities.get("audio_features"),
            video_frames=modalities.get("video_frames"),
        )

    def forward(
        self,
        input_ids: torch.Tensor,
        targets: torch.Tensor | None = None,
        modalities: Mapping[str, torch.Tensor] | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        if input_ids.ndim != 2 or input_ids.dtype not in (torch.int32, torch.int64):
            raise ValueError("input_ids must be an integer tensor [batch, sequence]")
        if input_ids.shape[1] < 1:
            raise ValueError("input_ids must contain at least one token")
        if targets is not None and targets.shape != input_ids.shape:
            raise ValueError("targets must have the same shape as input_ids")
        prefix = self._prefix(modalities)
        text_tokens = self.token_embedding(input_ids)
        if prefix is not None:
            if prefix.shape[0] != input_ids.shape[0]:
                raise ValueError("modality and text batch sizes must match")
            if prefix.shape[-1] != self.config.n_embd:
                raise ValueError("modality hidden size does not match language model")
            hidden = torch.cat((prefix, text_tokens), dim=1)
        else:
            hidden = text_tokens
        if hidden.shape[1] > self.config.block_size:
            raise ValueError(
                "combined modality prefix and text exceed configured block_size"
            )
        positions = torch.arange(hidden.shape[1], device=input_ids.device)
        hidden = self.dropout(hidden + self.position_embedding(positions))
        hidden = self.final_norm(self.blocks(hidden))
        logits = self.lm_head(hidden[:, -input_ids.shape[1]:, :])
        loss = None
        if targets is not None:
            loss = nn.functional.cross_entropy(
                logits.reshape(-1, logits.shape[-1]), targets.reshape(-1), ignore_index=-100
            )
        return logits, loss

    @torch.no_grad()
    def generate(
        self,
        input_ids: torch.Tensor,
        *,
        modalities: Mapping[str, torch.Tensor] | None = None,
        max_new_tokens: int = 100,
        temperature: float = 0.8,
        top_k: int | None = 40,
    ) -> torch.Tensor:
        if temperature <= 0:
            raise ValueError("temperature must be greater than zero")
        if max_new_tokens < 0:
            raise ValueError("max_new_tokens cannot be negative")
        was_training = self.training
        self.eval()
        try:
            result = input_ids
            for _ in range(max_new_tokens):
                context = result[:, -self.config.block_size:]
                prefix = self._prefix(modalities)
                if prefix is not None and prefix.shape[1] + context.shape[1] > self.config.block_size:
                    room = self.config.block_size - prefix.shape[1]
                    if room < 1:
                        raise ValueError("multimodal prefix leaves no room for text context")
                    context = context[:, -room:]
                logits, _ = self(context, modalities=modalities)
                next_logits = logits[:, -1, :] / temperature
                if top_k is not None:
                    k = max(1, min(int(top_k), next_logits.shape[-1]))
                    threshold = torch.topk(next_logits, k).values[:, [-1]]
                    next_logits = next_logits.masked_fill(next_logits < threshold, float("-inf"))
                next_token = torch.multinomial(torch.softmax(next_logits, dim=-1), 1)
                result = torch.cat((result, next_token), dim=1)
            return result
        finally:
            self.train(was_training)
