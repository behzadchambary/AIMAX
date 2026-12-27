#!/usr/bin/env python3
"""Merge a locally trained TITAN LoRA adapter into its local base model."""
import argparse
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Merge local AIMAX TITAN LoRA adapter")
    parser.add_argument("--base-model", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    base, adapter, output = [Path(x).expanduser().resolve() for x in (args.base_model, args.adapter, args.output_dir)]
    if not base.is_dir() or not adapter.is_dir():
        parser.error("Base model and adapter must be local directories.")
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be empty or absent.")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel
    model = AutoModelForCausalLM.from_pretrained(str(base), local_files_only=True, trust_remote_code=False, device_map="cpu")
    model = PeftModel.from_pretrained(model, str(adapter), local_files_only=True)
    merged = model.merge_and_unload()
    tokenizer = AutoTokenizer.from_pretrained(str(base), local_files_only=True, trust_remote_code=False)
    output.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(str(output), safe_serialization=True)
    tokenizer.save_pretrained(str(output))
    print(f"Merged model saved locally: {output}")


if __name__ == "__main__":
    main()
