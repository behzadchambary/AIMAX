"""Held-out bilingual evaluation of TITAN image/audio/video-to-text checkpoints."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import torch

from .bpe_tokenizer import tokenizer_from_checkpoint
from .evaluate import is_abstention, normalize, token_f1
from .media import load_audio_features, load_image, load_video_frames
from .multimodal_data import validate_multimodal_manifest
from .provenance import sha256_file
from .unified_inference import load_unified_model


def evaluate_multimodal(checkpoint_path: str, data_path: str, manifest_path: str, output: str | None = None, device_name: str | None = None, max_new_tokens: int = 96):
    if max_new_tokens < 1:
        raise ValueError("max_new_tokens must be positive.")
    data_file = Path(data_path)
    manifest = validate_multimodal_manifest(data_file, manifest_path)
    root = data_file.parent
    rows = [json.loads(line) for line in data_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError("Multimodal evaluation dataset is empty.")
    model, device, checkpoint = load_unified_model(checkpoint_path, device_name)
    tokenizer = tokenizer_from_checkpoint(checkpoint)
    checkpoint_tokenizer_sha = checkpoint.get("tokenizer_sha256")
    manifest_tokenizer = manifest.get("tokenizer")
    if bool(checkpoint_tokenizer_sha) != bool(manifest_tokenizer):
        raise ValueError("Evaluation manifest and checkpoint tokenizer provenance do not match.")
    if manifest_tokenizer and manifest_tokenizer.get("sha256") != checkpoint_tokenizer_sha:
        raise ValueError("Evaluation dataset tokenizer checksum does not match checkpoint.")
    max_frames = checkpoint.get("modality_config", {}).get("max_video_frames", 4)
    groups = defaultdict(list)
    for index, row in enumerate(rows, 1):
        kind, language = row.get("kind"), row.get("language")
        prompt, reference = row.get("prompt"), row.get("answer")
        if kind not in {"image", "audio", "video"} or language not in {"fa", "en"}:
            raise ValueError(f"Invalid modality/language at line {index}.")
        if not isinstance(prompt, str) or not isinstance(reference, str):
            raise ValueError(f"Invalid prompt/answer at line {index}.")
        media_path = Path(row["path"])
        if not media_path.is_absolute():
            media_path = root / media_path
        if kind == "image":
            modalities = {"images": load_image(media_path)}
        elif kind == "audio":
            modalities = {"audio_features": load_audio_features(media_path)}
        else:
            modalities = {"video_frames": load_video_frames(media_path, max_frames=max_frames)}
        modalities = {key: value.to(device) for key, value in modalities.items()}
        evidence = row.get("evidence")
        effective_prompt = prompt
        if isinstance(evidence, str) and evidence.strip():
            effective_prompt = f"Use only the supplied evidence. Do not guess if it is insufficient.\nEvidence: {evidence}\nQuestion: {prompt}"
        encoded = tokenizer.encode(f"User: {effective_prompt}\nAssistant:")
        if not encoded:
            raise ValueError(f"Prompt is empty after tokenization at line {index}.")
        with torch.inference_mode():
            prefix_length = model._prefix(modalities).shape[1]
            room = model.config.block_size - prefix_length
            if room < 1:
                raise ValueError("Media tokens exceed the model context window.")
            input_ids = torch.tensor([encoded[-room:]], dtype=torch.long, device=device)
            generated = model.generate(input_ids, modalities=modalities, max_new_tokens=max_new_tokens, temperature=0.8, top_k=40)
        prediction = tokenizer.decode(generated[0, input_ids.shape[1]:].tolist()).strip()
        answerable = row.get("answerable")
        if answerable is not None and not isinstance(answerable, bool):
            raise ValueError(f"answerable must be boolean at line {index}.")
        abstained = is_abstention(prediction)
        evidence_terms = set(normalize(evidence).split()) if isinstance(evidence, str) else set()
        prediction_terms = set(normalize(prediction).split())
        overlap = len(prediction_terms & evidence_terms) / max(1, len(prediction_terms)) if evidence_terms else None
        groups[(kind, language)].append({
            "exact_match": float(normalize(prediction) == normalize(reference)),
            "token_f1": token_f1(prediction, reference),
            "abstained": abstained,
            "abstention_correct": float(abstained == (not answerable)) if answerable is not None else None,
            "evidence_term_overlap": overlap,
            "prediction": prediction,
            "reference": reference,
        })
    report = {"checkpoint_step": int(checkpoint["step"]), "checkpoint_sha256": sha256_file(checkpoint_path), "dataset_sha256": manifest["corpus"]["sha256"], "sample_count": len(rows), "groups": {}}
    for (kind, language), samples in sorted(groups.items()):
        report["groups"][f"{kind}/{language}"] = {
            "count": len(samples),
            "exact_match": sum(x["exact_match"] for x in samples) / len(samples),
            "token_f1": sum(x["token_f1"] for x in samples) / len(samples),
            "abstention_accuracy": (sum(x["abstention_correct"] for x in samples if x["abstention_correct"] is not None) / sum(x["abstention_correct"] is not None for x in samples)) if any(x["abstention_correct"] is not None for x in samples) else None,
            "mean_evidence_term_overlap": (sum(x["evidence_term_overlap"] for x in samples if x["evidence_term_overlap"] is not None) / sum(x["evidence_term_overlap"] is not None for x in samples)) if any(x["evidence_term_overlap"] is not None for x in samples) else None,
            "samples": samples,
        }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if output:
        destination = Path(output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", default="artifacts/multimodal-evaluation.json")
    parser.add_argument("--device", default=None)
    parser.add_argument("--max-new-tokens", type=int, default=96)
    args = parser.parse_args()
    evaluate_multimodal(args.checkpoint, args.data, args.manifest, args.output, args.device, args.max_new_tokens)


if __name__ == "__main__":
    main()