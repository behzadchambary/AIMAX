"""Local command-line inference for trained TITAN checkpoints."""
from __future__ import annotations

import argparse
from pathlib import Path

import torch

from .bpe_tokenizer import tokenizer_from_checkpoint
from .config import ModelConfig
from .model import TitanLanguageModel
from .tokenizer import ByteTokenizer


def load_model(checkpoint_path: str | Path, device: str | None = None):
    target = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    checkpoint = torch.load(checkpoint_path, map_location=target, weights_only=True)
    if not isinstance(checkpoint, dict) or checkpoint.get("format") != "titan-from-scratch-v1":
        raise ValueError("Unsupported or non-TITAN checkpoint format.")
    config = ModelConfig.from_dict(checkpoint["config"])
    model = TitanLanguageModel(config).to(target)
    model.load_state_dict(checkpoint["model"], strict=True)
    model.eval()
    return model, target, checkpoint


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--tokens", type=int, default=120)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top-k", type=int, default=40)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--repetition-penalty", type=float, default=1.1)
    parser.add_argument("--device", default=None)
    args = parser.parse_args()

    if args.tokens < 0 or args.top_k < 1:
        parser.error("--tokens must be non-negative and --top-k must be positive")
    model, device, checkpoint = load_model(args.checkpoint, args.device)
    tokenizer = tokenizer_from_checkpoint(checkpoint)
    encoded = tokenizer.encode(args.prompt)
    if not encoded:
        parser.error("Prompt must not be empty.")
    encoded = encoded[-model.config.block_size:]
    input_ids = torch.tensor([encoded], dtype=torch.long, device=device)
    with torch.inference_mode():
        generated = model.generate(
            input_ids,
            max_new_tokens=args.tokens,
            temperature=args.temperature,
            top_k=args.top_k,
            top_p=args.top_p,
            repetition_penalty=args.repetition_penalty,
        )
    answer = tokenizer.decode(generated[0, len(encoded):].tolist()).strip()
    print(answer)
    print(f"\n[checkpoint_step={checkpoint['step']} device={device}]")


if __name__ == "__main__":
    main()
