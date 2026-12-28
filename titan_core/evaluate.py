"""Bilingual held-out evaluation for TITAN text checkpoints.

Reports loss, exact match, token F1, UTF-8 replacement rate, and per-language
metrics. These are engineering signals, not a substitute for expert review.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import torch

from .bpe_tokenizer import tokenizer_from_checkpoint
from .inference import load_model
from .provenance import sha256_file


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.findall(r"[\w]+", text, flags=re.UNICODE))


def is_abstention(text: str) -> bool:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    markers = (
        "i don't know", "i do not know", "insufficient evidence",
        "not enough information", "cannot determine", "unable to determine",
        "نمی دانم", "نمی‌دانم", "اطلاعات کافی نیست", "اطلاعات کافی ندارم",
        "قابل تعیین نیست", "مشخص نیست",
    )
    return any(marker in normalized for marker in markers)


def token_f1(prediction: str, reference: str) -> float:
    predicted = normalize(prediction).split()
    expected = normalize(reference).split()
    if not predicted or not expected:
        return float(predicted == expected)
    from collections import Counter
    p, r = Counter(predicted), Counter(expected)
    overlap = sum((p & r).values())
    if overlap == 0:
        return 0.0
    precision, recall = overlap / len(predicted), overlap / len(expected)
    return 2 * precision * recall / (precision + recall)


def greedy_generate(model, prompt: str, tokenizer, device, max_new_tokens: int) -> str:
    encoded = tokenizer.encode(prompt)
    if not encoded:
        raise ValueError("Evaluation prompt cannot be empty.")
    sequence = torch.tensor([encoded[-model.config.block_size:]], dtype=torch.long, device=device)
    was_training = model.training
    model.eval()
    with torch.inference_mode():
        for _ in range(max_new_tokens):
            logits, _ = model(sequence[:, -model.config.block_size:])
            next_token = logits[:, -1].argmax(dim=-1, keepdim=True)
            sequence = torch.cat((sequence, next_token), dim=1)
    model.train(was_training)
    return tokenizer.decode(sequence[0, len(encoded[-model.config.block_size:]):].tolist()).strip()


def evaluate(checkpoint: str, dataset: str, output: str | None, device_name: str | None, max_new_tokens: int):
    model, device, metadata = load_model(checkpoint, device_name)
    tokenizer = tokenizer_from_checkpoint(metadata)
    groups = defaultdict(list)
    rows = [json.loads(line) for line in Path(dataset).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError("Evaluation dataset is empty.")
    for index, row in enumerate(rows, 1):
        language = row.get("language")
        prompt, reference = row.get("prompt"), row.get("answer")
        if language not in {"fa", "en"} or not isinstance(prompt, str) or not isinstance(reference, str):
            raise ValueError(f"Invalid evaluation record at line {index}; require language fa/en, prompt and answer.")
        evidence = row.get("evidence")
        effective_prompt = (f"Use only the evidence. Do not guess; if it is insufficient, clearly say so.\nEvidence: {evidence}\nQuestion: {prompt}") if isinstance(evidence, str) and evidence.strip() else prompt
        prediction = greedy_generate(model, effective_prompt, tokenizer, device, max_new_tokens)
        evidence_terms = set(normalize(evidence).split()) if isinstance(evidence, str) else set()
        prediction_terms = set(normalize(prediction).split())
        grounded_ratio = (len(prediction_terms & evidence_terms) / max(1, len(prediction_terms))) if evidence_terms else None
        answerable = row.get("answerable")
        if answerable is not None and not isinstance(answerable, bool):
            raise ValueError(f"answerable must be boolean at line {index}.")
        abstained = is_abstention(prediction)
        groups[language].append({
            "exact_match": float(normalize(prediction) == normalize(reference)),
            "abstention_correct": float(abstained == (not answerable)) if answerable is not None else None,
            "abstained": abstained,
            "token_f1": token_f1(prediction, reference),
            "replacement_rate": prediction.count("\ufffd") / max(1, len(prediction)),
            "evidence_term_overlap": grounded_ratio,
            "prediction": prediction,
            "reference": reference,
        })
    report = {
        "checkpoint_step": int(metadata["step"]),
        "checkpoint_sha256": sha256_file(checkpoint),
        "dataset_sha256": sha256_file(dataset),
        "device": str(device),
        "sample_count": len(rows),
        "languages": {},
    }
    for language, samples in sorted(groups.items()):
        report["languages"][language] = {
            "count": len(samples),
            "exact_match": sum(s["exact_match"] for s in samples) / len(samples),
            "token_f1": sum(s["token_f1"] for s in samples) / len(samples),
            "utf8_replacement_rate": sum(s["replacement_rate"] for s in samples) / len(samples),
            "mean_evidence_term_overlap": (sum(s["evidence_term_overlap"] for s in samples if s["evidence_term_overlap"] is not None) / sum(s["evidence_term_overlap"] is not None for s in samples)) if any(s["evidence_term_overlap"] is not None for s in samples) else None,
            "abstention_accuracy": (sum(s["abstention_correct"] for s in samples if s["abstention_correct"] is not None) / sum(s["abstention_correct"] is not None for s in samples)) if any(s["abstention_correct"] is not None for s in samples) else None,
            "samples": samples,
        }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if output:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--dataset", required=True, help="JSONL records: language, prompt, answer")
    parser.add_argument("--output", default="artifacts/evaluation.json")
    parser.add_argument("--device", default=None)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    args = parser.parse_args()
    if args.max_new_tokens < 1:
        parser.error("--max-new-tokens must be positive")
    evaluate(args.checkpoint, args.dataset, args.output, args.device, args.max_new_tokens)


if __name__ == "__main__":
    main()
