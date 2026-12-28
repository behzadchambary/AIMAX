"""Native multimodal building blocks for TITAN Stage 2.

These modules are randomly initialized PyTorch components. They do not load
pretrained weights, call hosted inference APIs, or claim production capability.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import torch
from torch import nn


@dataclass(frozen=True)
class ModalityConfig:
    hidden_size: int = 256
    patch_size: int = 16
    vision_channels: int = 3
    audio_features: int = 80
    max_video_frames: int = 32
    dropout: float = 0.1

    def __post_init__(self) -> None:
        if self.hidden_size < 8:
            raise ValueError("hidden_size must be at least 8")
        if self.patch_size < 2:
            raise ValueError("patch_size must be at least 2")
        if self.vision_channels < 1 or self.audio_features < 1:
            raise ValueError("input channel/feature counts must be positive")
        if self.max_video_frames < 1:
            raise ValueError("max_video_frames must be positive")
        if not 0 <= self.dropout < 1:
            raise ValueError("dropout must be in [0, 1)")


class VisionEncoder(nn.Module):
    """Patchify images into a sequence of learned visual tokens."""

    def __init__(self, config: ModalityConfig) -> None:
        super().__init__()
        self.patch = nn.Conv2d(
            config.vision_channels, config.hidden_size,
            kernel_size=config.patch_size, stride=config.patch_size,
        )
        self.norm = nn.LayerNorm(config.hidden_size)

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        if images.ndim != 4:
            raise ValueError("images must have shape [batch, channels, height, width]")
        if images.shape[-2] < self.patch.kernel_size[0] or images.shape[-1] < self.patch.kernel_size[1]:
            raise ValueError("image is smaller than one patch")
        tokens = self.patch(images).flatten(2).transpose(1, 2)
        return self.norm(tokens)


class AudioEncoder(nn.Module):
    """Encode log-mel-like features [batch, features, time] as audio tokens."""

    def __init__(self, config: ModalityConfig) -> None:
        super().__init__()
        self.input_features = config.audio_features
        self.conv = nn.Sequential(
            nn.Conv1d(config.audio_features, config.hidden_size, kernel_size=5, padding=2),
            nn.GELU(),
            nn.Conv1d(config.hidden_size, config.hidden_size, kernel_size=3, padding=1),
        )
        self.norm = nn.LayerNorm(config.hidden_size)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        if features.ndim != 3 or features.shape[1] != self.input_features:
            raise ValueError(
                f"audio features must have shape [batch, {self.input_features}, time]"
            )
        return self.norm(self.conv(features).transpose(1, 2))


class VideoEncoder(nn.Module):
    """Encode sampled video frames using the shared image patch encoder."""

    def __init__(self, config: ModalityConfig) -> None:
        super().__init__()
        self.max_video_frames = config.max_video_frames
        self.frame_encoder = VisionEncoder(config)
        self.temporal_embedding = nn.Embedding(config.max_video_frames, config.hidden_size)

    def forward(self, frames: torch.Tensor) -> torch.Tensor:
        if frames.ndim != 5:
            raise ValueError(
                "frames must have shape [batch, frames, channels, height, width]"
            )
        batch, count, channels, height, width = frames.shape
        if count < 1 or count > self.max_video_frames:
            raise ValueError("video frame count is outside configured limits")
        encoded = self.frame_encoder(frames.reshape(batch * count, channels, height, width))
        _, patches, hidden = encoded.shape
        encoded = encoded.reshape(batch, count, patches, hidden)
        positions = torch.arange(count, device=frames.device)
        encoded = encoded + self.temporal_embedding(positions)[None, :, None, :]
        return encoded.reshape(batch, count * patches, hidden)


class MultimodalFusion(nn.Module):
    """Project and concatenate available modality tokens with learned type IDs."""

    MODALITIES = ("text", "vision", "audio", "video")

    def __init__(self, config: ModalityConfig) -> None:
        super().__init__()
        self.type_embeddings = nn.Embedding(len(self.MODALITIES), config.hidden_size)
        self.norm = nn.LayerNorm(config.hidden_size)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, streams: Mapping[str, torch.Tensor]) -> torch.Tensor:
        unknown = set(streams) - set(self.MODALITIES)
        if unknown:
            raise ValueError(f"unsupported modalities: {sorted(unknown)}")
        if not streams:
            raise ValueError("at least one modality stream is required")
        batch_sizes = {tensor.shape[0] for tensor in streams.values()}
        hidden_sizes = {tensor.shape[-1] for tensor in streams.values()}
        if len(batch_sizes) != 1 or len(hidden_sizes) != 1:
            raise ValueError("all streams must share batch and hidden dimensions")
        tokens = []
        for modality in self.MODALITIES:
            if modality not in streams:
                continue
            value = streams[modality]
            if value.ndim != 3:
                raise ValueError(f"{modality} stream must have shape [batch, tokens, hidden]")
            type_id = self.MODALITIES.index(modality)
            tokens.append(value + self.type_embeddings.weight[type_id].view(1, 1, -1))
        return self.dropout(self.norm(torch.cat(tokens, dim=1)))


class TitanMultimodalEncoder(nn.Module):
    """Stage 2 multimodal encoder scaffold; not yet a trained generative model."""

    def __init__(self, config: ModalityConfig | None = None) -> None:
        super().__init__()
        self.config = config or ModalityConfig()
        self.vision = VisionEncoder(self.config)
        self.audio = AudioEncoder(self.config)
        self.video = VideoEncoder(self.config)
        self.fusion = MultimodalFusion(self.config)
        self.text_projection = nn.LazyLinear(self.config.hidden_size)

    def forward(
        self,
        *,
        text: torch.Tensor | None = None,
        images: torch.Tensor | None = None,
        audio_features: torch.Tensor | None = None,
        video_frames: torch.Tensor | None = None,
    ) -> torch.Tensor:
        streams: dict[str, torch.Tensor] = {}
        if text is not None:
            if text.ndim != 3:
                raise ValueError("text must have shape [batch, tokens, hidden]")
            streams["text"] = self.text_projection(text)
        if images is not None:
            streams["vision"] = self.vision(images)
        if audio_features is not None:
            streams["audio"] = self.audio(audio_features)
        if video_frames is not None:
            streams["video"] = self.video(video_frames)
        return self.fusion(streams)
