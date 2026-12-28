"""Train TITAN from random initialization with validation and resumable checkpoints."""
from __future__ import annotations

import argparse
import math
import os
import random
import tempfile
from pathlib import Path
from typing import Any

import torch

from .bpe_tokenizer import BPETokenizer
from .config import ModelConfig
from .data import TokenBlockDataset
from .model import TitanLanguageModel
from .provenance import sha256_file, validate_manifest
from .tokenizer import ByteTokenizer


def save_checkpoint(
    path: Path,
    model: TitanLanguageModel,
    optimizer: torch.optim.Optimizer,
    step: int,
    loss: float,
    corpus_size: int,
    tokenizer_payload: dict[str, Any] | None = None,
    corpus_sha256: str | None = None,
    tokenizer_sha256: str | None = None,
    validation_loss: float | None = None,
    best_validation_loss: float | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "titan-from-scratch-v1",
        "step": int(step),
        "loss": float(loss),
        "corpus_size": int(corpus_size),
        "corpus_sha256": corpus_sha256,
        "tokenizer_sha256": tokenizer_sha256,
        "validation_loss": validation_loss,
        "best_validation_loss": best_validation_loss,
        "config": model.config.to_dict(),
        "tokenizer": tokenizer_payload,
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "torch_rng_state": torch.get_rng_state(),
        "cuda_rng_state": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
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


def load_training_checkpoint(
    path: Path,
    model: TitanLanguageModel,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    corpus_size: int,
    tokenizer_payload: dict[str, Any] | None = None,
    corpus_sha256: str | None = None,
    tokenizer_sha256: str | None = None,
    return_metrics: bool = False,
) -> int | tuple[int, float]:
    """Restore model, optimizer and RNG state from a trusted local checkpoint."""
    checkpoint: dict[str, Any] = torch.load(
        path, map_location=device, weights_only=True
    )
    if checkpoint.get("format") != "titan-from-scratch-v1":
        raise ValueError("Unsupported checkpoint format.")
    if checkpoint.get("config") != model.config.to_dict():
        raise ValueError("Checkpoint model configuration does not match this run.")
    if checkpoint.get("corpus_size") != corpus_size:
        raise ValueError("Training corpus size changed; refusing unsafe resume.")
    if checkpoint.get("tokenizer") != tokenizer_payload:
        raise ValueError("Checkpoint tokenizer does not match this training run.")
    if corpus_sha256 is not None and checkpoint.get("corpus_sha256") != corpus_sha256:
        raise ValueError("Training corpus content changed; refusing unsafe resume.")
    if tokenizer_sha256 is not None and checkpoint.get("tokenizer_sha256") != tokenizer_sha256:
        raise ValueError("Tokenizer file changed; refusing unsafe resume.")
    model.load_state_dict(checkpoint["model"])
    optimizer.load_state_dict(checkpoint["optimizer"])
    torch.set_rng_state(checkpoint["torch_rng_state"].cpu())
    if device.type == "cuda" and checkpoint.get("cuda_rng_state"):
        torch.cuda.set_rng_state_all(checkpoint["cuda_rng_state"])
    random.setstate(checkpoint["python_rng_state"])
    step = int(checkpoint["step"])
    if return_metrics:
        stored_best = checkpoint.get("best_validation_loss")
        return step, float(stored_best) if stored_best is not None else float("inf")
    return step


@torch.no_grad()
def estimate_loss(
    model: TitanLanguageModel,
    dataset: TokenBlockDataset,
    device: torch.device,
    batch_size: int,
    batches: int,
) -> float:
    model.eval()
    losses = []
    sample_count = min(len(dataset), batch_size * batches)
    fixed_indices = torch.linspace(0, len(dataset) - 1, steps=sample_count).round().long().tolist()
    for offset in range(0, sample_count, batch_size):
        indices = fixed_indices[offset:offset + batch_size]
        samples = [dataset[index] for index in indices]
        inputs = torch.stack([item[0] for item in samples]).to(device)
        targets = torch.stack([item[1] for item in samples]).to(device)
        _, loss = model(inputs, targets)
        if loss is None or not torch.isfinite(loss):
            raise RuntimeError("Validation produced a non-finite loss.")
        losses.append(float(loss.cpu()))
    model.train()
    return sum(losses) / len(losses)


def learning_rate_at_step(step: int, total_steps: int, base_lr: float, min_lr: float, warmup_steps: int) -> float:
    if base_lr <= 0 or min_lr < 0 or min_lr > base_lr:
        raise ValueError("Learning rates must satisfy 0 <= min_lr <= base_lr and base_lr > 0.")
    if total_steps < 1 or step < 1 or step > total_steps or warmup_steps < 0 or warmup_steps > total_steps:
        raise ValueError("Invalid learning-rate schedule step configuration; warmup cannot exceed total steps.")
    if warmup_steps and step <= warmup_steps:
        return base_lr * step / warmup_steps
    decay_steps = max(1, total_steps - warmup_steps)
    progress = min(1.0, max(0.0, (step - warmup_steps) / decay_steps))
    return min_lr + 0.5 * (base_lr - min_lr) * (1.0 + math.cos(math.pi * progress))


def train(args: argparse.Namespace) -> None:
    accumulation_steps = int(getattr(args, "gradient_accumulation_steps", 1))
    if accumulation_steps < 1:
        raise ValueError("gradient-accumulation-steps must be positive.")
    if min(args.steps, args.batch_size, args.eval_batches, args.eval_every, args.log_every, args.save_every) < 1:
        raise ValueError("steps, batch-size, eval-batches and eval-every must be positive.")
    if not 0.05 <= args.validation_fraction <= 0.4:
        raise ValueError("validation-fraction must be between 0.05 and 0.4.")
    device = torch.device(
        args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    )
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available.")
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    if device.type == "cuda":
        torch.cuda.manual_seed_all(args.seed)

    corpus_path = Path(args.corpus)
    manifest = validate_manifest(corpus_path, args.manifest)
    tokenizer = BPETokenizer.load(args.tokenizer) if args.tokenizer else ByteTokenizer()
    if args.tokenizer:
        metadata = manifest.get("tokenizer", {})
        if metadata.get("sha256") != sha256_file(args.tokenizer) or metadata.get("vocab_size") != tokenizer.vocab_size:
            raise ValueError("BPE tokenizer does not match the corpus provenance manifest.")
        if corpus_path.suffix.lower() != ".u16":
            raise ValueError("BPE tokenizers require a uint16 .u16 corpus.")
        tokenizer_payload = tokenizer.to_dict()
    else:
        if corpus_path.suffix.lower() == ".u16":
            raise ValueError("A .u16 corpus requires its matching --tokenizer JSON file.")
        if manifest.get("tokenizer"):
            raise ValueError("This manifest declares a learned tokenizer; pass --tokenizer.")
        tokenizer_payload = None

    config = ModelConfig(
        vocab_size=tokenizer.vocab_size,
        block_size=args.block_size,
        n_layer=args.layers,
        n_head=args.heads,
        n_embd=args.embedding,
        dropout=args.dropout,
    )
    tokenizer_file_sha256 = sha256_file(args.tokenizer) if args.tokenizer else None
    corpus_size = corpus_path.stat().st_size
    token_count = corpus_size // 2 if corpus_path.suffix.lower() == ".u16" else corpus_size
    split = int(token_count * (1.0 - args.validation_fraction))
    train_data = TokenBlockDataset(corpus_path, config.block_size, 0, split)
    validation_data = TokenBlockDataset(corpus_path, config.block_size, split, token_count)

    model = TitanLanguageModel(config).to(device)
    latest_output = Path(args.output)
    best_output = Path(args.best_output) if getattr(args, "best_output", None) else latest_output.with_name(latest_output.stem + ".best" + latest_output.suffix)
    if best_output.resolve() == latest_output.resolve():
        raise ValueError("Best inference checkpoint path must differ from latest resumable checkpoint path.")
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay
    )
    start_step = 0
    best_validation = float("inf")
    last_validation = None
    if args.resume:
        start_step, best_validation = load_training_checkpoint(
            Path(args.resume), model, optimizer, device, corpus_size, tokenizer_payload,
            manifest["corpus"]["sha256"], tokenizer_file_sha256, return_metrics=True,
        )
        print(f"resumed_from_step={start_step}", flush=True)

    if args.min_lr < 0 or args.min_lr > args.learning_rate or args.warmup_steps < 0:
        raise ValueError("Require 0 <= min-lr <= learning-rate and warmup-steps >= 0.")
    model.train()
    last_loss = float("nan")
    if start_step >= args.steps:
        raise ValueError("Checkpoint already reached or exceeded requested total steps.")

    for step in range(start_step + 1, args.steps + 1):
        current_lr = learning_rate_at_step(step, args.steps, args.learning_rate, args.min_lr, args.warmup_steps)
        for group in optimizer.param_groups:
            group["lr"] = current_lr
        optimizer.zero_grad(set_to_none=True)
        micro_losses = []
        for _micro_step in range(accumulation_steps):
            indices = torch.randint(len(train_data), (args.batch_size,)).tolist()
            samples = [train_data[index] for index in indices]
            inputs = torch.stack([item[0] for item in samples]).to(device)
            targets = torch.stack([item[1] for item in samples]).to(device)
            _, loss = model(inputs, targets)
            if loss is None or not torch.isfinite(loss):
                raise RuntimeError(f"Non-finite training loss at step {step}.")
            (loss / accumulation_steps).backward()
            micro_losses.append(float(loss.detach().cpu()))
        torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        optimizer.step()
        last_loss = sum(micro_losses) / len(micro_losses)

        if step == 1 or step % args.log_every == 0:
            print(
                f"step={step}/{args.steps} train_loss={last_loss:.5f} "
                f"device={device.type} lr={current_lr:.7g} parameters={sum(p.numel() for p in model.parameters()):,}",
                flush=True,
            )
        if step % args.eval_every == 0 or step == args.steps:
            val_loss = estimate_loss(
                model, validation_data, device, args.batch_size, args.eval_batches
            )
            last_validation = val_loss
            improved = val_loss < best_validation
            best_validation = min(best_validation, val_loss)
            print(f"step={step} validation_loss={val_loss:.5f} best={best_validation:.5f}", flush=True)
            if improved:
                save_checkpoint(
                    best_output, model, optimizer, step, last_loss, corpus_size,
                    tokenizer_payload, manifest["corpus"]["sha256"], tokenizer_file_sha256,
                    validation_loss=val_loss, best_validation_loss=best_validation,
                )
            model.train()
        if step % args.save_every == 0 or step == args.steps:
            save_checkpoint(
                latest_output, model, optimizer, step, last_loss, corpus_size, tokenizer_payload,
                manifest["corpus"]["sha256"], tokenizer_file_sha256,
                validation_loss=last_validation, best_validation_loss=best_validation,
            )

    print(f"training_complete checkpoint={args.output} final_train_loss={last_loss:.5f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, help="Prepared byte .bin corpus or learned-token .u16 corpus")
    parser.add_argument("--output", default="artifacts/titan-stage1.pt", help="Latest resumable base checkpoint")
    parser.add_argument("--best-output", default=None, help="Best validation checkpoint; defaults beside --output")
    parser.add_argument("--manifest", required=True, help="Rights and checksum manifest created by prepare_data")
    parser.add_argument("--tokenizer", default=None, help="Learned TITAN BPE tokenizer JSON; required for .u16 corpora")
    parser.add_argument("--resume", default=None, help="Resume from a trusted local checkpoint")
    parser.add_argument("--steps", type=int, default=1000, help="Total target steps, not additional steps")
    parser.add_argument("--batch-size", type=int, default=16, help="Micro-batch size")
    parser.add_argument("--gradient-accumulation-steps", type=int, default=1, help="Accumulate micro-batches before each optimizer update")
    parser.add_argument("--block-size", type=int, default=256)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--embedding", type=int, default=256)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--min-lr", type=float, default=3e-5)
    parser.add_argument("--warmup-steps", type=int, default=100)
    parser.add_argument("--weight-decay", type=float, default=0.1)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--validation-fraction", type=float, default=0.1)
    parser.add_argument("--eval-every", type=int, default=100)
    parser.add_argument("--eval-batches", type=int, default=10)
    parser.add_argument("--log-every", type=int, default=20)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", default=None, help="cpu, cuda, or cuda:0")
    return parser


if __name__ == "__main__":
    train(build_parser().parse_args())
