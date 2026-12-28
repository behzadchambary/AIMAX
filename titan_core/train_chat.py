"""Instruction-tune TITAN locally from rights-reviewed JSONL conversations."""
from __future__ import annotations

import argparse
import random
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from .bpe_tokenizer import tokenizer_from_checkpoint
from .chat_data import ChatTurnDataset
from .config import ModelConfig
from .inference import load_model
from .model import TitanLanguageModel
from .provenance import sha256_file, validate_manifest
from .train import save_checkpoint
from .tokenizer import ByteTokenizer


def train_chat(args: argparse.Namespace) -> None:
    if min(args.steps, args.batch_size, args.eval_every, args.save_every, args.log_every) < 1:
        raise ValueError("steps, batch-size, eval-every and save-every must be positive.")
    if not 0.05 <= args.validation_fraction <= 0.4:
        raise ValueError("validation-fraction must be between 0.05 and 0.4.")
    data_path = Path(args.data)
    validate_manifest(data_path, args.manifest)
    rows = [line for line in data_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) < 2:
        raise ValueError("At least two conversations are required for train/validation split.")
    random.Random(args.seed).shuffle(rows)
    split = max(1, min(len(rows) - 1, int(len(rows) * (1.0 - args.validation_fraction))))
    import json
    train_rows = [json.loads(row) for row in rows[:split]]
    validation_rows = [json.loads(row) for row in rows[split:]]
    base_checkpoint = None
    if args.base_checkpoint:
        model, device, base_checkpoint = load_model(args.base_checkpoint, args.device)
        tokenizer = tokenizer_from_checkpoint(base_checkpoint)
        config = model.config
        tokenizer_payload = base_checkpoint.get("tokenizer")
        tokenizer_file_sha256 = base_checkpoint.get("tokenizer_sha256")
    else:
        tokenizer = ByteTokenizer()
        tokenizer_payload = None
        tokenizer_file_sha256 = None
        config = ModelConfig(block_size=args.block_size, n_layer=args.layers, n_head=args.heads,
                             n_embd=args.embedding, dropout=args.dropout)
        device = torch.device(args.device or ("cuda" if torch.cuda.is_available() else "cpu"))
        if device.type == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA was requested but is not available.")
        torch.manual_seed(args.seed)
        model = TitanLanguageModel(config).to(device)
    train_data = ChatTurnDataset(train_rows, config.block_size, tokenizer=tokenizer)
    validation_data = ChatTurnDataset(validation_rows, config.block_size, tokenizer=tokenizer)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    loader = DataLoader(train_data, batch_size=args.batch_size, shuffle=True)
    iterator = iter(loader)
    model.train()
    last_loss = float("nan")
    for step in range(1, args.steps + 1):
        try:
            inputs, targets = next(iterator)
        except StopIteration:
            iterator = iter(loader)
            inputs, targets = next(iterator)
        inputs, targets = inputs.to(device), targets.to(device)
        optimizer.zero_grad(set_to_none=True)
        _, loss = model(inputs, targets)
        if loss is None or not torch.isfinite(loss):
            raise RuntimeError(f"Non-finite assistant-only loss at step {step}.")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        optimizer.step()
        last_loss = float(loss.detach().cpu())
        if step == 1 or step % args.log_every == 0:
            print(f"step={step}/{args.steps} assistant_loss={last_loss:.5f} device={device}", flush=True)
        if step % args.eval_every == 0 or step == args.steps:
            model.eval()
            with torch.inference_mode():
                batch_losses = []
                val_loader = DataLoader(validation_data, batch_size=args.batch_size, shuffle=False)
                for vx, vy in val_loader:
                    _, val_loss = model(vx.to(device), vy.to(device))
                    if val_loss is None or not torch.isfinite(val_loss):
                        raise RuntimeError("Validation produced a non-finite loss.")
                    batch_losses.append(float(val_loss.cpu()))
            print(f"step={step} validation_assistant_loss={sum(batch_losses)/len(batch_losses):.5f}", flush=True)
            model.train()
        if step % args.save_every == 0 or step == args.steps:
            save_checkpoint(Path(args.output), model, optimizer, step, last_loss, data_path.stat().st_size, tokenizer_payload, sha256_file(data_path), tokenizer_file_sha256)
    print(f"chat_training_complete checkpoint={args.output} final_assistant_loss={last_loss:.5f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="JSONL chat conversations")
    parser.add_argument("--manifest", required=True, help="Rights/checksum manifest for the JSONL file")
    parser.add_argument("--output", default="artifacts/titan-chat.pt")
    parser.add_argument("--base-checkpoint", default=None, help="Fine-tune an existing local TITAN base checkpoint instead of starting another random model")
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--block-size", type=int, default=512)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--embedding", type=int, default=256)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--weight-decay", type=float, default=0.1)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--validation-fraction", type=float, default=0.1)
    parser.add_argument("--eval-every", type=int, default=100)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--log-every", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", default=None)
    return parser


if __name__ == "__main__":
    train_chat(build_parser().parse_args())
