"""Train TITAN's from-scratch multimodal-to-text pathway on paired local data.

JSONL format: {"kind":"image|audio|video","path":"...","language":"fa|en",
"prompt":"...","answer":"..."}.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
import os
import random
import tempfile
from pathlib import Path

import torch

from .bpe_tokenizer import BPETokenizer, tokenizer_from_checkpoint
from .config import ModelConfig
from .inference import load_model
from .media import load_audio_features, load_image, load_video_frames
from .multimodal import ModalityConfig
from .multimodal_data import validate_multimodal_manifest
from .provenance import sha256_file
from .tokenizer import ByteTokenizer
from .train import save_checkpoint
from .unified import TitanUnifiedModel


@lru_cache(maxsize=64)
def _cached_image(path: str):
    return load_image(path)


@lru_cache(maxsize=64)
def _cached_audio(path: str):
    return load_audio_features(path)


@lru_cache(maxsize=32)
def _cached_video(path: str, max_frames: int):
    return load_video_frames(path, max_frames=max_frames)

def initialize_from_base(model: TitanUnifiedModel, base_model: torch.nn.Module):
    """Copy compatible text-model tensors from an already loaded local base model."""
    if base_model.config.to_dict() != model.config.to_dict():
        raise ValueError("Base checkpoint architecture must exactly match multimodal text architecture.")
    target = model.state_dict()
    source = base_model.state_dict()
    missing = [key for key, value in source.items() if key not in target or target[key].shape != value.shape]
    if missing:
        raise ValueError(f"Unified model is missing compatible base tensors: {missing[:5]}")
    for key, value in source.items():
        target[key] = value.detach().clone()
    model.load_state_dict(target, strict=True)
    return None


def save_best_inference_checkpoint(path: Path, model: TitanUnifiedModel, *, step: int, config: ModelConfig,
                                  modality: ModalityConfig, tokenizer_payload, tokenizer_sha256,
                                  base_checkpoint_sha256, data_sha256, validation_loss, validation_by_group):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "titan-unified-v1", "checkpoint_kind": "best-inference", "step": int(step),
        "config": config.to_dict(), "modality_config": modality.__dict__,
        "tokenizer": tokenizer_payload, "tokenizer_sha256": tokenizer_sha256,
        "base_checkpoint_sha256": base_checkpoint_sha256, "data_sha256": data_sha256,
        "last_validation_loss": float(validation_loss),
        "best_validation_loss": float(validation_loss), "validation_by_group": validation_by_group,
        "model": model.state_dict(),
    }
    fd, temporary = tempfile.mkstemp(prefix=path.name, dir=path.parent)
    os.close(fd)
    try:
        torch.save(payload, temporary)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

def prepare_record(row, tokenizer, block_size, root, max_video_frames=4):
    kind, prompt, answer = row.get("kind"), row.get("prompt"), row.get("answer")
    language = row.get("language")
    if kind not in {"image", "audio", "video"} or language not in {"fa", "en"}:
        raise ValueError("Each multimodal record needs kind image/audio/video and language fa/en.")
    if not isinstance(prompt, str) or not isinstance(answer, str) or not answer.strip():
        raise ValueError("Each multimodal record needs a prompt and non-empty answer.")
    if not isinstance(row.get("path"), str) or not row["path"].strip():
        raise ValueError("Each multimodal record needs a media path.")
    media_path = Path(row["path"])
    if not media_path.is_absolute():
        media_path = root / media_path
    media_path = media_path.resolve()
    if not media_path.is_file():
        raise FileNotFoundError(media_path)
    if kind == "image":
        modalities = {"images": _cached_image(str(media_path))}
    elif kind == "audio":
        modalities = {"audio_features": _cached_audio(str(media_path))}
    else:
        modalities = {"video_frames": _cached_video(str(media_path), max_video_frames)}
    prefix = tokenizer.encode(f"User: {prompt}\nAssistant:")
    response = tokenizer.encode(" " + answer.strip() + "\n")
    if len(response) >= block_size:
        response = response[: block_size - 1]
    prefix = prefix[-(block_size - len(response)):]
    if not prefix:
        raise ValueError("Prompt leaves no room for an assistant response.")
    combined = prefix + response
    inputs = torch.tensor([combined[:-1]], dtype=torch.long)
    targets = torch.tensor([[-100] * (len(prefix) - 1) + response], dtype=torch.long)
    return inputs, targets, modalities


def train(args):
    _cached_image.cache_clear()
    _cached_audio.cache_clear()
    _cached_video.cache_clear()
    accumulation_steps = int(getattr(args, "gradient_accumulation_steps", 1))
    if accumulation_steps < 1:
        raise ValueError("gradient-accumulation-steps must be positive.")
    if min(args.steps, args.eval_every, args.save_every, args.log_every, args.max_eval_examples, args.max_video_frames) < 1:
        raise ValueError("steps, eval-every and save-every must be positive.")
    if not 0.05 <= args.validation_fraction <= 0.4:
        raise ValueError("validation-fraction must be between 0.05 and 0.4.")
    data_path = Path(args.data)
    manifest = validate_multimodal_manifest(data_path, args.manifest)
    root = data_path.parent
    rows = [json.loads(line) for line in data_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) < 4:
        raise ValueError("At least four paired examples are required.")
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    random.Random(args.seed).shuffle(rows)
    split = max(1, min(len(rows)-1, int(len(rows) * (1 - args.validation_fraction))))
    train_rows, validation_rows = rows[:split], rows[split:]
    base_model_metadata = None
    if args.base_checkpoint:
        base_model, _, loaded_base_checkpoint = load_model(args.base_checkpoint, "cpu")
        base_model_metadata = {
            "tokenizer": loaded_base_checkpoint.get("tokenizer"),
            "tokenizer_sha256": loaded_base_checkpoint.get("tokenizer_sha256"),
        }
        del loaded_base_checkpoint
        tokenizer = tokenizer_from_checkpoint(base_model_metadata)
        if args.tokenizer:
            if not isinstance(tokenizer, BPETokenizer):
                raise ValueError("A byte-token base checkpoint cannot be paired with an explicit BPE tokenizer.")
            if tokenizer.to_dict() != BPETokenizer.load(args.tokenizer).to_dict():
                raise ValueError("Explicit tokenizer does not match the base checkpoint tokenizer.")
        config = base_model.config
        tokenizer_payload = base_model_metadata.get("tokenizer")
    else:
        tokenizer = BPETokenizer.load(args.tokenizer) if args.tokenizer else ByteTokenizer()
        tokenizer_payload = tokenizer.to_dict() if args.tokenizer else None
        config = ModelConfig(vocab_size=tokenizer.vocab_size, block_size=args.block_size, n_layer=args.layers,
                             n_head=args.heads, n_embd=args.embedding, dropout=args.dropout)
    if tokenizer_payload is not None and not manifest.get("tokenizer"):
        raise ValueError("A learned tokenizer requires its checksum in the multimodal manifest.")
    if tokenizer_payload is None and manifest.get("tokenizer"):
        raise ValueError("Multimodal manifest requires a learned tokenizer checkpoint or --tokenizer.")
    if args.tokenizer:
        tokenizer_metadata = manifest.get("tokenizer", {})
        if tokenizer_metadata.get("sha256") != sha256_file(args.tokenizer) or tokenizer_metadata.get("vocab_size") != tokenizer.vocab_size:
            raise ValueError("BPE tokenizer does not match multimodal manifest.")
    elif manifest.get("tokenizer") and not args.base_checkpoint:
        raise ValueError("Multimodal manifest declares BPE; pass --tokenizer or --base-checkpoint.")
    if manifest.get("tokenizer") and tokenizer_payload is not None and manifest["tokenizer"].get("vocab_size") != tokenizer.vocab_size:
        raise ValueError("Multimodal manifest tokenizer vocabulary does not match checkpoint.")
    tokenizer_file_sha256 = sha256_file(args.tokenizer) if args.tokenizer else (base_model_metadata.get("tokenizer_sha256") if base_model_metadata else None)
    if manifest.get("tokenizer") and tokenizer_file_sha256 != manifest["tokenizer"].get("sha256"):
        raise ValueError("Multimodal manifest tokenizer checksum does not match base checkpoint or tokenizer file.")
    modality = ModalityConfig(hidden_size=config.n_embd, patch_size=16,
                              audio_features=80, max_video_frames=args.max_video_frames,
                              dropout=config.dropout)
    model = TitanUnifiedModel(config, modality)
    device = torch.device(args.device or ("cuda" if torch.cuda.is_available() else "cpu"))
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable.")
    model.to(device)
    if args.base_checkpoint:
        initialize_from_base(model, base_model)
        del base_model
    base_checkpoint_sha256 = sha256_file(args.base_checkpoint) if args.base_checkpoint else None
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    best_validation = float("inf")
    latest_output = Path(args.output)
    best_output = Path(args.best_output) if getattr(args, "best_output", None) else latest_output.with_name(latest_output.stem + ".best" + latest_output.suffix)
    if best_output.resolve() == latest_output.resolve():
        raise ValueError("Best inference checkpoint path must differ from latest resumable checkpoint path.")
    last_validation = None
    last_validation_by_group = {}
    start_step = 0
    if args.resume:
        checkpoint = torch.load(args.resume, map_location=device, weights_only=True)
        if checkpoint.get("format") != "titan-unified-v1":
            raise ValueError("Unsupported multimodal checkpoint format.")
        if checkpoint.get("config") != config.to_dict() or checkpoint.get("modality_config") != modality.__dict__:
            raise ValueError("Resume checkpoint architecture does not match this run.")
        if checkpoint.get("data_sha256") != manifest["corpus"]["sha256"]:
            raise ValueError("Multimodal dataset changed; refusing unsafe resume.")
        if checkpoint.get("tokenizer") != tokenizer_payload:
            raise ValueError("Multimodal checkpoint tokenizer does not match this run.")
        if checkpoint.get("tokenizer_sha256") != tokenizer_file_sha256:
            raise ValueError("Multimodal checkpoint tokenizer checksum does not match this run.")
        if checkpoint.get("base_checkpoint_sha256") != base_checkpoint_sha256:
            raise ValueError("Multimodal resume base checkpoint does not match this run.")
        model.load_state_dict(checkpoint["model"], strict=True)
        optimizer.load_state_dict(checkpoint["optimizer"])
        torch.set_rng_state(checkpoint["torch_rng_state"].cpu())
        random.setstate(checkpoint["python_rng_state"])
        if device.type == "cuda" and checkpoint.get("cuda_rng_state"):
            torch.cuda.set_rng_state_all(checkpoint["cuda_rng_state"])
        start_step = int(checkpoint["step"])
        best_validation = float(checkpoint.get("best_validation_loss", best_validation))
        last_validation = checkpoint.get("last_validation_loss")
        last_validation_by_group = checkpoint.get("validation_by_group", {})
        print(f"resumed_from_step={start_step}", flush=True)
    if start_step >= args.steps:
        raise ValueError("Checkpoint already reached or exceeded requested total steps.")
    balanced_groups = {}
    for item in train_rows:
        balanced_groups.setdefault((item["kind"], item["language"]), []).append(item)
    group_keys = sorted(balanced_groups)
    for step in range(start_step + 1, args.steps + 1):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        micro_losses = []
        sampled_kinds = set()
        for _micro_step in range(accumulation_steps):
            selected_group = random.choice(group_keys)
            row = random.choice(balanced_groups[selected_group])
            sampled_kinds.add(row["kind"] + "/" + row["language"])
            inputs, targets, modalities = prepare_record(row, tokenizer, config.block_size, root, args.max_video_frames)
            modalities = {key: value.to(device) for key, value in modalities.items()}
            inputs, targets = inputs.to(device), targets.to(device)
            _, loss = model(inputs, targets, modalities)
            if loss is None or not torch.isfinite(loss):
                raise RuntimeError(f"Non-finite multimodal loss at step {step}.")
            (loss / accumulation_steps).backward()
            micro_losses.append(float(loss.detach().cpu()))
        torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        optimizer.step()
        last_train_loss = sum(micro_losses) / len(micro_losses)
        if step == 1 or step % args.log_every == 0:
            print(f"step={step}/{args.steps} groups={sorted(sampled_kinds)} loss={last_train_loss:.5f}", flush=True)
        if step % args.eval_every == 0 or step == args.steps:
            model.eval()
            scores = {}
            with torch.inference_mode():
                for validation in validation_rows[:args.max_eval_examples]:
                    vx, vy, vm = prepare_record(validation, tokenizer, config.block_size, root, args.max_video_frames)
                    _, vl = model(vx.to(device), vy.to(device), {k:v.to(device) for k,v in vm.items()})
                    if vl is None or not torch.isfinite(vl):
                        raise RuntimeError("Multimodal validation loss is non-finite.")
                    key = f"{validation['kind']}/{validation['language']}"
                    scores.setdefault(key, []).append(float(vl.cpu()))
            means = {key: sum(values) / len(values) for key, values in sorted(scores.items())}
            last_validation = sum(sum(values) for values in scores.values()) / sum(len(values) for values in scores.values())
            improved = last_validation < best_validation
            best_validation = min(best_validation, last_validation)
            last_validation_by_group = means
            print(f"step={step} validation_assistant_loss={last_validation:.5f} best={best_validation:.5f} by_group={means}", flush=True)
            if improved:
                save_best_inference_checkpoint(
                    best_output, model, step=step, config=config, modality=modality,
                    tokenizer_payload=tokenizer_payload, tokenizer_sha256=tokenizer_file_sha256,
                    base_checkpoint_sha256=base_checkpoint_sha256, data_sha256=manifest["corpus"]["sha256"],
                    validation_loss=last_validation, validation_by_group=means,
                )
        if step % args.save_every == 0 or step == args.steps:
            path = Path(args.output)
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "format": "titan-unified-v1", "step": step,
                "config": config.to_dict(),
                "modality_config": modality.__dict__,
                "tokenizer": tokenizer_payload,
                "tokenizer_sha256": tokenizer_file_sha256,
                "base_checkpoint_sha256": base_checkpoint_sha256,
                "model": model.state_dict(),
                "optimizer": optimizer.state_dict(),
                "last_validation_loss": last_validation,
                "best_validation_loss": best_validation,
                "validation_by_group": last_validation_by_group,
                "data_sha256": manifest["corpus"]["sha256"],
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
    print(f"multimodal_training_complete checkpoint={args.output}")


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", default="artifacts/titan-unified.pt", help="Latest resumable training checkpoint")
    parser.add_argument("--best-output", default=None, help="Best validation inference checkpoint; defaults beside --output")
    parser.add_argument("--resume", default=None, help="Resume from a trusted local unified checkpoint")
    parser.add_argument("--tokenizer", default=None, help="Learned BPE tokenizer JSON; must match multimodal manifest")
    parser.add_argument("--base-checkpoint", default=None, help="Initialize multimodal text backbone and tokenizer from a trained local TITAN base checkpoint")
    parser.add_argument("--steps", type=int, default=3000)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=1, help="Paired media examples accumulated per optimizer update")
    parser.add_argument("--block-size", type=int, default=512)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--embedding", type=int, default=256)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--weight-decay", type=float, default=0.1)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--validation-fraction", type=float, default=0.15)
    parser.add_argument("--max-video-frames", type=int, default=4)
    parser.add_argument("--max-eval-examples", type=int, default=16)
    parser.add_argument("--eval-every", type=int, default=100)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--log-every", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", default=None)
    return parser


if __name__ == "__main__":
    train(build_parser().parse_args())
