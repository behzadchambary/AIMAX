"""Load and query a trained TITAN unified multimodal checkpoint locally."""
from __future__ import annotations

import argparse
from pathlib import Path

import torch

from .bpe_tokenizer import tokenizer_from_checkpoint
from .config import ModelConfig
from .media import load_audio_features, load_image, load_video_frames
from .multimodal import ModalityConfig
from .tokenizer import ByteTokenizer
from .unified import TitanUnifiedModel


def load_unified_model(checkpoint_path: str | Path, device: str | None = None):
    target = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    checkpoint = torch.load(checkpoint_path, map_location=target, weights_only=True)
    if not isinstance(checkpoint, dict) or checkpoint.get("format") != "titan-unified-v1":
        raise ValueError("Unsupported unified TITAN checkpoint format.")
    config = ModelConfig.from_dict(checkpoint["config"])
    modality_config = ModalityConfig(**checkpoint["modality_config"])
    model = TitanUnifiedModel(config, modality_config).to(target)
    model.load_state_dict(checkpoint["model"], strict=True)
    model.eval()
    return model, target, checkpoint


def load_modality(kind: str | None, path: str | None, max_video_frames: int = 4):
    if not kind:
        return None
    if not path:
        raise ValueError("A media path is required for the selected modality.")
    if kind == "image":
        return {"images": load_image(path)}
    if kind == "audio":
        return {"audio_features": load_audio_features(path)}
    if kind == "video":
        return {"video_frames": load_video_frames(path, max_frames=max_video_frames)}
    raise ValueError("kind must be image, audio, or video")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--kind", choices=["image", "audio", "video"])
    parser.add_argument("--media", default=None)
    parser.add_argument("--tokens", type=int, default=128)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top-k", type=int, default=40)
    parser.add_argument("--device", default=None)
    args = parser.parse_args()
    model, device, checkpoint = load_unified_model(args.checkpoint, args.device)
    tokenizer = tokenizer_from_checkpoint(checkpoint)
    encoded = tokenizer.encode(f"User: {args.prompt}\nAssistant:")
    if not encoded:
        parser.error("Prompt must not be empty.")
    modalities = load_modality(args.kind, args.media, checkpoint.get("modality_config", {}).get("max_video_frames", 4))
    if modalities:
        modalities = {key: value.to(device) for key, value in modalities.items()}
        with torch.inference_mode():
            prefix_tokens = model._prefix(modalities).shape[1]
    else:
        prefix_tokens = 0
    room = model.config.block_size - prefix_tokens
    if room < 1:
        parser.error("Media prefix exceeds the model context window.")
    input_ids = torch.tensor([encoded[-room:]], dtype=torch.long, device=device)
    with torch.inference_mode():
        output = model.generate(
            input_ids, modalities=modalities, max_new_tokens=args.tokens,
            temperature=args.temperature, top_k=args.top_k,
        )
    answer = tokenizer.decode(output[0, input_ids.shape[1]:].tolist()).strip()
    print(answer)
    print(f"\n[checkpoint_step={checkpoint['step']} device={device}]")

if __name__ == "__main__":
    main()
