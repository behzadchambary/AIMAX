#!/usr/bin/env python3
"""Offline LoRA fine-tuning for AIMAX TITAN text models.

Training data is JSONL with one {"prompt": "...", "completion": "..."} record
per line. Base model files must already exist locally; online model downloads
and telemetry are disabled.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def load_records(path: Path):
    records = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        prompt, completion = row.get("prompt"), row.get("completion")
        if not isinstance(prompt, str) or not prompt.strip() or not isinstance(completion, str) or not completion.strip():
            raise ValueError(f"Line {line_no} must contain non-empty prompt and completion strings.")
        records.append((prompt, completion))
    if len(records) < 20:
        raise ValueError("At least 20 reviewed examples are required for a fine-tuning run.")
    return records


def main():
    parser = argparse.ArgumentParser(description="Fine-tune a local AIMAX TITAN model with LoRA")
    parser.add_argument("--base-model", required=True, help="Absolute path to a local Transformers causal language model")
    parser.add_argument("--train-file", required=True, help="Reviewed JSONL prompt/completion dataset")
    parser.add_argument("--output-dir", required=True, help="Output directory for the LoRA adapter")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-accumulation", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--max-length", type=int, default=4096)
    parser.add_argument("--lora-rank", type=int, default=16)
    args = parser.parse_args()

    base = Path(args.base_model).expanduser().resolve()
    data_path = Path(args.train_file).expanduser().resolve()
    output = Path(args.output_dir).expanduser().resolve()
    if not base.is_dir() or not data_path.is_file():
        parser.error("Base model directory and training JSONL must already exist locally.")
    if not 1 <= args.batch_size <= 16 or not 1 <= args.gradient_accumulation <= 256:
        parser.error("Batch size or gradient accumulation is outside the safe range.")
    if not 512 <= args.max_length <= 32768 or not 4 <= args.lora_rank <= 128:
        parser.error("Sequence length or LoRA rank is outside the supported range.")

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

    import torch
    from torch.utils.data import Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments
    from peft import LoraConfig, TaskType, get_peft_model

    records = load_records(data_path)
    tokenizer = AutoTokenizer.from_pretrained(str(base), local_files_only=True, trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        str(base), local_files_only=True, trust_remote_code=False,
        torch_dtype=torch.bfloat16 if torch.cuda.is_available() and torch.cuda.is_bf16_supported()
        else (torch.float16 if torch.cuda.is_available() else torch.float32),
        device_map="auto" if torch.cuda.is_available() else None,
    )
    target_modules = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    lora = LoraConfig(
        task_type=TaskType.CAUSAL_LM, r=args.lora_rank, lora_alpha=args.lora_rank * 2,
        lora_dropout=0.05, target_modules=target_modules, bias="none",
    )
    model = get_peft_model(model, lora)
    model.config.use_cache = False

    class PromptCompletionDataset(Dataset):
        def __len__(self):
            return len(records)

        def __getitem__(self, index):
            prompt, completion = records[index]
            prompt_ids = tokenizer(prompt, add_special_tokens=True, truncation=True,
                                    max_length=args.max_length // 2)["input_ids"]
            completion_ids = tokenizer(completion + (tokenizer.eos_token or ""), add_special_tokens=False,
                                       truncation=True, max_length=args.max_length - len(prompt_ids))["input_ids"]
            input_ids = (prompt_ids + completion_ids)[:args.max_length]
            labels = ([-100] * len(prompt_ids) + completion_ids)[:args.max_length]
            return {"input_ids": input_ids, "attention_mask": [1] * len(input_ids), "labels": labels}

    def collate(rows):
        max_len = max(len(row["input_ids"]) for row in rows)
        pad = tokenizer.pad_token_id
        return {
            "input_ids": torch.tensor([row["input_ids"] + [pad] * (max_len-len(row["input_ids"])) for row in rows]),
            "attention_mask": torch.tensor([row["attention_mask"] + [0] * (max_len-len(row["attention_mask"])) for row in rows]),
            "labels": torch.tensor([row["labels"] + [-100] * (max_len-len(row["labels"])) for row in rows]),
        }

    output.mkdir(parents=True, exist_ok=True)
    training = TrainingArguments(
        output_dir=str(output), num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation,
        learning_rate=args.learning_rate, logging_steps=10,
        save_strategy="epoch", report_to="none",
        fp16=torch.cuda.is_available() and not torch.cuda.is_bf16_supported(),
        bf16=torch.cuda.is_available() and torch.cuda.is_bf16_supported(),
        gradient_checkpointing=True, remove_unused_columns=False,
        optim="adamw_torch", dataloader_pin_memory=torch.cuda.is_available(),
    )
    trainer = Trainer(model=model, args=training, train_dataset=PromptCompletionDataset(), data_collator=collate)
    trainer.train()
    model.save_pretrained(str(output))
    tokenizer.save_pretrained(str(output))
    print(json.dumps({"status": "adapter_saved", "examples": len(records), "output": str(output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
