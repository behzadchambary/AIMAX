# TITAN: Three-Stage From-Scratch Build

## Non-negotiable engineering rules

- TITAN's core model parameters are initialized randomly; no pretrained checkpoint is loaded.
- No external AI inference API or API key is used.
- Third-party infrastructure may host our own code, but does not become an AI inference dependency.
- Dataset sources, licenses, consent, provenance, and removal requests must be tracked.
- Training and inference are separate workloads. The current Render Free web service is not a training host.
- A feature is not marked ready until automated tests and a real runtime smoke test pass.

## Stage 1 — Language foundation

Deliverables:
1. UTF-8 byte tokenizer (bootstrap tokenizer, 256 token IDs).
2. Decoder-only causal Transformer with random initialization.
3. Local corpus preparation, memory-mapped data windows, training CLI.
4. Atomic checkpointing and local checkpoint inference.
5. Unit tests for tokenization, model forward/loss, context limits, and data preparation.

Initial implementation lives in `titan_core/`. It is a research/bootstrap model, not yet a useful general assistant. Byte tokenization is deliberately simple and inefficient; a learned tokenizer is a later Stage 1 milestone after a sufficiently large, licensed corpus is available.

Stage 1 exit criteria:
- Reproducible training run on a declared CPU/GPU host.
- Training loss decreases on a held-out corpus without data leakage.
- Checkpoint can be reloaded and generates valid UTF-8 output.
- Persian and English evaluation sets are maintained separately.
- No model-quality claims before benchmark results exist.

## Stage 2 — Multimodal and specialist capabilities

Build native TITAN subsystems and their training/evaluation pipelines for:
- vision and image understanding;
- speech recognition and speech generation, including Persian;
- image, audio/music, and video generation/understanding;
- code understanding, code generation, and tool-use planning.

Each subsystem gets its own architecture, data pipeline, objective functions, checkpoints, safety evaluation, and resource profile. Shared representations or a unified multimodal backbone are introduced only when experiments demonstrate a benefit. No pretrained weights are silently substituted for from-scratch training.

## Stage 3 — Integrated intelligence and autonomy

Build:
- a central planner/router that coordinates TITAN-owned subsystems;
- long-term memory with user visibility, export, correction, and deletion;
- consent-gated learning from user interactions;
- offline evaluation, model registry, staged rollout, and rollback;
- secure agent execution with sandboxing, least privilege, approvals, and audit logs;
- AIMAX integration across all 28 specialist tool pages.

## Compute and data reality

Training a competitive foundation model from zero requires a large, legally usable corpus, substantial GPU compute, and repeated experiments. The first implementation is intentionally small enough to test on a modest machine; it is not equivalent to a production-scale foundation model. The AIMAX Render Free web instance (512 MiB RAM and no GPU) cannot train or serve a meaningful TITAN model. Do not start paid compute or incur charges without explicit owner approval.

## Current status

Stage 1 source scaffold is under active development. Code being present in Git does not mean a model has been trained. Model weights, training corpus, benchmark results, and production inference remain outstanding until produced and verified.
