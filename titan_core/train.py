"""Train TITAN's first language model from random initialization."""
from __future__ import annotations

import argparse
import os
import random
import tempfile
from pathlib import Path

import torch

from .config import ModelConfig
from .data import TokenBlockDataset
from .model import TitanLanguageModel


def save_checkpoint(
    path: Path,
    model: TitanLanguageModel,
    optimizer: torch.optim.Optimizer,
    step: int,
    loss: float,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "titan-from-scratch-v1",
        "step": step,
        "loss": loss,
        "config": model.config.to_dict(),
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "torch_rng_state": torch.get_rng_state(),
        "python_rng_state": random.getstate(),
    }
    fd, temporary = tempfile.mkstemp(prefix=path.name, dir=path.parent)
    os.close(fd)
    try:
        torch.save(payload, temporary)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def train(args: argparse.Namespace) -> None:
    if args.steps < 1 or args.batch_size < 1:
        raise ValueError("steps and batch-size must be positive.")
    device = torch.device(
        args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    )
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available.")
    torch.manual_seed(args.seed)
    random.seed(args.seed)

    config = ModelConfig(
        block_size=args.block_size,
        n_layer=args.layers,
        n_head=args.heads,
        n_embd=args.embedding,
        dropout=args.dropout,
    )
    dataset = TokenBlockDataset(args.corpus, config.block_size)
    model = TitanLanguageModel(config).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay
    )
    model.train()
    last_loss = float("nan")

    for step in range(1, args.steps + 1):
        indices = torch.randint(len(dataset), (args.batch_size,)).tolist()
        samples = [dataset[index] for index in indices]
        inputs = torch.stack([item[0] for item in samples]).to(device)
        targets = torch.stack([item[1] for item in samples]).to(device)
        optimizer.zero_grad(set_to_none=True)
        _, loss = model(inputs, targets)
        if loss is None or not torch.isfinite(loss):
            raise RuntimeError(f"Non-finite training loss at step {step}.")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        optimizer.step()
        last_loss = float(loss.detach().cpu())

        if step == 1 or step % args.log_every == 0:
            print(
                f"step={step}/{args.steps} loss={last_loss:.5f} "
                f"device={device.type} parameters={sum(p.numel() for p in model.parameters()):,}",
                flush=True,
            )
        if step % args.save_every == 0 or step == args.steps:
            save_checkpoint(
                Path(args.output), model, optimizer, step, last_loss
            )

    print(f"training_complete checkpoint={args.output} final_loss={last_loss:.5f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, help="Prepared raw-byte .bin corpus")
    parser.add_argument("--output", default="artifacts/titan-stage1.pt")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--block-size", type=int, default=256)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--embedding", type=int, default=256)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=0.1)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--log-every", type=int, default=20)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", default=None, help="cpu, cuda, or cuda:0")
    return parser


if __name__ == "__main__":
    train(build_parser().parse_args())
