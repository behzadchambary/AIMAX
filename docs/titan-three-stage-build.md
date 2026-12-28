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
3. Local corpus preparation, memory-mapped data windows, rights/provenance manifests, and training CLI.
4. Atomic checkpointing and local checkpoint inference.
5. Contiguous train/validation split, resumable optimizer/model/RNG checkpoints, and checksum validation for corpus manifests.
6. Unit tests for tokenization, model forward/loss, context limits, data preparation, checkpoint restoration, and provenance tamper detection.

Initial implementation lives in `titan_core/`. It is a research/bootstrap model, not yet a useful general assistant. Byte tokenization is deliberately simple and inefficient; a learned tokenizer is a later Stage 1 milestone after a sufficiently large, licensed corpus is available.



Every training corpus must have a manifest declaring a rights basis, a reference, source description, languages, source-file checksums, and the final corpus checksum. The trainer rejects missing manifests or a corpus whose checksum has changed. This records declared provenance; it does not replace a human legal review.

Example local workflow:

```bash
python -m titan_core.prepare_data --source ./training_text --output ./data/titan-corpus.bin --rights-basis user-owned --rights-reference 'owner-provided dataset' --source-description 'Owner-created Persian and English text' --languages fa,en
python -m titan_core.train --corpus ./data/titan-corpus.bin --manifest ./data/titan-corpus.bin.manifest.json --steps 1000
# Continue the same run later:
python -m titan_core.train --corpus ./data/titan-corpus.bin --manifest ./data/titan-corpus.bin.manifest.json --steps 2000 --resume ./artifacts/titan-stage1.pt
```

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

## Current implementation status

- Stage 1: the small random-initialized text Transformer, byte tokenizer, corpus preparation, rights/provenance manifest, resumable trainer, checkpoint inference, and unit tests are present. CI has passed the Stage 1 test suite; no useful TITAN weights have been trained yet.
- Stage 2: initial randomly initialized image-patch, audio-feature, sampled-video-frame encoders, and modality-token fusion are present in `titan_core/multimodal.py`. These are architecture scaffolds only: there are no modality-specific training corpora, decoders, learned weights, or generation pipelines yet.
- Stage 3: an approval-gated action proposal/execution core and append-only audit log are present in `titan_core/agentic_workspace.py`. It has no live GitHub, browser, or Render handlers registered by default. The host app must provide authenticated, least-privilege adapters; deployment and destructive operations require owner approval.
- The CI workflow now compiles the complete TITAN package and discovers both Stage 1 and Stage 2/3 tests.

Code being present in Git does not mean a model has been trained or a live integration is operational. Model weights, a training corpus, benchmark results, multimodal decoders, live connectors, and production inference remain outstanding until produced and verified.


## Unified multimodal language path

`titan_core/unified.py` combines the locally initialized vision, audio-feature,
and video-frame encoders with the same causal Transformer language core. Modality
tokens are prepended as a conditioning context; the language head predicts the
next UTF-8 byte tokens. Gradients flow through the modality encoders during
paired training. The current Stage 2 tests cover text-only, image-conditioned,
audio/video-conditioned forward passes, backpropagation, context limits, and
generation mechanics.

This is an executable neural architecture, not yet a useful trained multimodal
assistant. Paired, rights-cleared multimodal datasets, preprocessing pipelines,
training/evaluation jobs, and modality-native output decoders are still required.


## Local chat runtime and instruction tuning

The local chat runtime is available after a compatible TITAN checkpoint has been trained:

- Interactive terminal: `python -m titan_core.chat --checkpoint artifacts/titan-chat.pt`
- Local HTTP API: `python -m titan_core.server --checkpoint artifacts/titan-chat.pt`
- API health: `GET http://127.0.0.1:8765/health`
- Chat request: `POST http://127.0.0.1:8765/v1/chat` with JSON `{"message":"سلام","conversation_id":"optional-stable-id"}`.
- Set `TITAN_API_TOKEN` before binding to a non-loopback host. The server refuses non-loopback binding without a token.

Chat instruction tuning uses JSONL conversations, one object per line:
```json
{"messages":[{"role":"system","content":"Answer clearly."},{"role":"user","content":"سلام"},{"role":"assistant","content":"درود!"}]}
```

Create and validate a rights/checksum manifest, then train:
```bash
python -m titan_core.prepare_chat_data --data data/chats.jsonl --rights-basis user-owned --rights-reference "owner-created conversations" --source-description "Owner-authored Persian and English assistant examples" --languages fa,en
python -m titan_core.train_chat --data data/chats.jsonl --manifest data/chats.jsonl.manifest.json --output artifacts/titan-chat.pt --steps 2000
python -m titan_core.chat --checkpoint artifacts/titan-chat.pt
```

The instruction trainer masks the loss so only assistant response tokens are targets. System and user messages are context. These commands do not download pretrained weights or call hosted inference APIs. No trained TITAN checkpoint or user-authorized training corpus is included in this repository; software tests with random weights do not demonstrate useful answer quality. Model size, data volume, training duration, and hardware must be selected and evaluated before production use.
