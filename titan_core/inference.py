"""Local inference for TITAN checkpoints trained from random initialization."""
from __future__ import annotations

import argparse
from pathlib import Path

import torch

from .config import ModelConfig
from .model import TitanLanguageModel
from .tokenizer import ByteTokenizer


def load_model(checkpoint_path: str | Path, device: str | None = None):
    target = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    checkpoint = torch.load(
        checkpoint_path, map_location=target, weights_only=True
    )
    if checkpoint.get("format") != "titan-from-scratch-v1":
        raise ValueError("Unsupported or non-TITAN checkpoint format.")
    config = ModelConfig.from_dict(checkpoint["config"])
    model = TitanLanguageModel(config).to(target)
    model.load_state_dict(checkpoint["model"])
    model.eval()
    return model, target, checkpoint


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--tokens", type=int, default=120)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--device", default=None)
    args = parser.parse_args()

    model, device, checkpoint = load_model(args.checkpoint, args.device)
    tokenizer = ByteTokenizer()
    encoded = tokenizer.encode(args.prompt)
    if not encoded:
        raise ValueError("Prompt must not be empty.")
    input_ids = torch.tensor([encoded], dtype=torch.long, device=device)
    generated = model.generate(
        input_ids, max_new_tokens=args.tokens, temperature=args.temperature
    )
    print(tokenizer.decode(generated[0].tolist()))
    print(
        f"\n[checkpoint_step={checkpoint['step']} "
        f"training_loss={checkpoint['loss']:.5f} device={device}]"
    )


if __name__ == "__main__":
    main()
