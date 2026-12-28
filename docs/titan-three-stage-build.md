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

Initial implementation lives in `titan_core/`. It includes a byte-token bootstrap path and an optional custom BPE tokenizer learned from the supplied local corpus. It remains a research model, not yet a useful general assistant.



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

- Stage 1: random-initialized text Transformer, byte and learned BPE tokenizers, UTF-8/uint16 corpus preparation, tokenizer/corpus provenance, warmup/cosine schedule, resumable trainer, checkpoint-specific inference/chat/API, assistant-only fine-tuning from a trained base checkpoint, bilingual evaluation, and unit tests are present. No useful TITAN weights have been trained yet.
- Stage 2: random-initialized image-patch, audio log-mel, sampled-video-frame encoders and modality fusion are present. Local image/WAV/FFmpeg preprocessing, paired-media dataset manifests, balanced multimodal-to-text training, validation by modality/language, and local media-conditioned inference are implemented and have CPU smoke coverage. There are still no trained multimodal weights, human-reviewed perception benchmarks, or media generation decoders.
- Stage 3: an approval-gated action proposal/execution core and append-only audit log are present in `titan_core/agentic_workspace.py`. It has no live GitHub, browser, or Render handlers registered by default. The host app must provide authenticated, least-privilege adapters; deployment and destructive operations require owner approval.
- The CI workflow compiles the TITAN package and tests language training, BPE, chat fine-tuning, local media preprocessing, paired multimodal training, and inference/checkpoint loading. A passing CPU smoke test does not prove model quality or GPU-scale readiness.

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


## Expanded Stage 1 training, bilingual evaluation, and Stage 2 media pipeline

Install the local runtime dependencies:

```bash
pip install -r requirements-titan-from-scratch.txt
```

The foundation trainer now supports linear warmup followed by cosine learning-rate decay:

```bash
python -m titan_core.train --corpus ./data/titan-corpus.bin --manifest ./data/titan-corpus.bin.manifest.json --steps 100000 --warmup-steps 2000 --learning-rate 3e-4 --min-lr 3e-5 --batch-size 16 --block-size 256
```

The bilingual evaluation JSONL format is one record per line:

```json
{"language":"fa","prompt":"پایتخت فرانسه کجاست؟","answer":"پاریس","evidence":"پاریس پایتخت فرانسه است."}
{"language":"en","prompt":"What is the capital of Japan?","answer":"Tokyo","evidence":"Tokyo is the capital of Japan."}
```

Run held-out evaluation and save a machine-readable report:

```bash
python -m titan_core.evaluate --checkpoint artifacts/titan-stage1.pt --dataset data/eval-fa-en.jsonl --output artifacts/evaluation.json
```

The report separates Persian and English and includes normalized exact match, token F1, invalid UTF-8 replacement rate, lexical overlap with supplied evidence, and abstention accuracy for examples explicitly marked answerable/unanswerable. Evidence overlap is only a heuristic; it cannot establish factual truth or replace expert review and adversarial hallucination tests.

### Paired image, audio, and video understanding

The local media path uses Pillow for image decoding, PyTorch STFT plus an internally constructed mel filterbank for WAV audio features, and FFmpeg for sampled video frames. Install FFmpeg on the training/inference host for video. No pretrained encoders or external inference services are used.

Each JSONL line points to a local media file and a human-written target answer:

```json
{"kind":"image","path":"media/photo-001.png","language":"fa","prompt":"در این تصویر چه چیزی دیده می‌شود؟","answer":"یک دوچرخه قرمز کنار دیوار است."}
{"kind":"audio","path":"media/speech-001.wav","language":"en","prompt":"What is being said?","answer":"Please close the door."}
{"kind":"video","path":"media/clip-001.mp4","language":"en","prompt":"Summarize the clip.","answer":"A person enters the room and sits down."}
```

Create a manifest that records both the dataset checksum and every referenced media file's checksum. The trainer rejects missing, changed, or path-escaping media assets:

```bash
python -m titan_core.multimodal_data --data data/multimodal.jsonl --rights-basis user-owned --rights-reference "owner-created or explicitly licensed media" --source-description "Reviewed Persian and English paired media examples" --languages fa,en
python -m titan_core.train_multimodal --data data/multimodal.jsonl --manifest data/multimodal.jsonl.manifest.json --base-checkpoint artifacts/titan-stage1.best.pt --output artifacts/titan-unified.pt --steps 30000 --gradient-accumulation-steps 4 --device cuda
python -m titan_core.unified_inference --checkpoint artifacts/titan-unified.pt --kind image --media media/photo-001.png --prompt "Describe this image in Persian."
python -m titan_core.unified_inference --checkpoint artifacts/titan-unified.pt --kind audio --media media/speech-001.wav --prompt "Transcribe and explain the speech."
python -m titan_core.unified_inference --checkpoint artifacts/titan-unified.pt --kind video --media media/clip-001.mp4 --prompt "Summarize this video."
```

Multimodal batches are balanced across available modality/language groups and validation loss is reported by group. The first implementation is a paired-media-to-text training path; it does not yet generate images, speech, music, or video. Audio support currently accepts PCM WAV (8/16/32-bit); video preprocessing requires FFmpeg.

## Explicit remaining work and acceptance gates

- No owner-approved production-scale Persian/English training corpus has been supplied or trained. The custom BPE tokenizer is a from-scratch bootstrap implementation; its large-corpus throughput and vocabulary quality still require profiling and evaluation.
- No full foundation pretraining run has been executed; no production-quality base checkpoint exists.
- The multimodal trainer, media decoders, and inference path have CPU smoke coverage, but no real-world trained image/audio/video checkpoint or human-reviewed perception benchmark exists.
- The lexical evidence overlap metric is a warning signal, not a factuality verifier. A separate human-curated adversarial benchmark and review protocol is required before making hallucination-reduction claims.
- GPU memory/time profiling, long-running training, checkpoint recovery under interruption, load testing, request queuing, and production security review remain required.
- The memory and consent-gated continual-learning workstream remains intentionally excluded from this change set, as requested.


### Learned bilingual tokenizer (from scratch)

The bootstrap byte tokenizer remains available, but a custom BPE tokenizer can now be learned directly from the rights-cleared local corpus. Its merge vocabulary is created from scratch and stored with the checkpoint; no third-party tokenizer or pretrained vocabulary is imported.

```bash
python -m titan_core.prepare_bpe_corpus --source ./training_text --output ./data/titan-corpus.u16 --tokenizer-output ./data/titan-bpe.json --vocab-size 2048 --rights-basis user-owned --rights-reference "owner-created Persian and English corpus" --source-description "Reviewed bilingual training text" --languages fa,en
python -m titan_core.train --corpus ./data/titan-corpus.u16 --manifest ./data/titan-corpus.u16.manifest.json --tokenizer ./data/titan-bpe.json --steps 100000 --warmup-steps 2000 --batch-size 16 --block-size 256
```

The tokenizer file checksum and vocabulary size are checked against the corpus manifest before training. Tokenizer configuration is embedded in the resulting checkpoint and reused by local inference, chat, API serving, and bilingual evaluation. The initial BPE trainer is a transparent research implementation; large-corpus throughput and memory profiling are still needed before scaling it to very large datasets.

Chat instruction tuning can now start from a trained base checkpoint rather than silently creating a second random model:

```bash
python -m titan_core.prepare_chat_data --data data/chats.jsonl --rights-basis user-owned --rights-reference "owner-created conversations" --source-description "Reviewed Persian and English assistant examples" --languages fa,en
python -m titan_core.train_chat --base-checkpoint artifacts/titan-stage1.best.pt --data data/chats.jsonl --manifest data/chats.jsonl.manifest.json --output artifacts/titan-chat.pt --steps 20000
python -m titan_core.chat --checkpoint artifacts/titan-chat.pt
```


The local chat API also accepts an optional `evidence` string (maximum 8,000 characters) with each chat request. When supplied, TITAN is instructed to answer only from that evidence and abstain if it is insufficient. This is a prompt-level grounding aid, not a formal guarantee against hallucinations. The API bounds concurrent generations and returns HTTP 503 with a retry hint when the model is busy.

### More scalable base training and one shared tokenizer across modalities

Base pretraining now supports gradient accumulation. The batch-size argument is the micro-batch size; gradient-accumulation-steps multiplies the effective batch size without requiring all examples to fit in memory at once:

```bash
python -m titan_core.train --corpus data/titan-corpus.u16 --manifest data/titan-corpus.u16.manifest.json --tokenizer data/titan-bpe.json --steps 100000 --batch-size 2 --gradient-accumulation-steps 8 --block-size 512 --device cuda
```

The same learned BPE vocabulary can be attached to the multimodal manifest, trained jointly with paired media, and reused at inference:

```bash
python -m titan_core.multimodal_data --data data/multimodal.jsonl --tokenizer data/titan-bpe.json --rights-basis user-owned --rights-reference "owner-created or explicitly licensed media" --source-description "Reviewed paired media" --languages fa,en
python -m titan_core.train_multimodal --data data/multimodal.jsonl --manifest data/multimodal.jsonl.manifest.json --base-checkpoint artifacts/titan-stage1.best.pt --output artifacts/titan-unified.pt --steps 30000 --device cuda
python -m titan_core.unified_inference --checkpoint artifacts/titan-unified.pt --kind video --media media/clip.mp4 --prompt "این ویدئو را به فارسی خلاصه کن."
```

Image preprocessing uses Pillow. PCM WAV audio is decoded internally; common compressed audio formats can be decoded locally through FFmpeg. Video frames are sampled locally through FFmpeg. CI installs FFmpeg and runs media-decoding integration tests when validating the branch.

These are still supervised perception pathways: the model learns from human-written media/answer pairs. A successful smoke test verifies data flow, not semantic perception quality. No trained TITAN base or multimodal checkpoint has yet been produced from a large, reviewed corpus.
### Corpus quality audit before any expensive training run

Run the local audit before creating a large token corpus. It reports approximate Persian/Arabic-script and Latin-script coverage, duplicate-line ratio, line-length statistics, malformed Unicode replacement characters, and per-file counts:

```bash
python -m titan_core.audit_corpus --source ./training_text --output ./artifacts/corpus-audit.json
```

The audit is a data-quality aid, not a language classifier or a legal/privacy review. Inspect its report and the dataset rights manifest before training.
### Multimodal held-out evaluation

Evaluate a trained unified checkpoint against a separate, rights-reviewed JSONL media set. The report is split by modality and language and includes exact match, token F1, evidence overlap heuristics, and abstention accuracy when answerability labels are supplied:

```bash
python -m titan_core.evaluate_multimodal --checkpoint artifacts/titan-unified.pt --data data/multimodal-eval.jsonl --manifest data/multimodal-eval.jsonl.manifest.json --output artifacts/multimodal-evaluation.json --device cuda
```

Use a genuinely held-out set: do not reuse training examples or near-duplicates as the evaluation benchmark. These metrics are diagnostics, not proof of human-level perception or factual reliability.
### Local API load test before any public release

After starting TITAN with a trained local checkpoint and a strong bearer token, measure latency, throughput, and overload responses. The benchmark never prints the token or request body:

```bash
python -m titan_core.benchmark_server --url http://127.0.0.1:8765 --token "$TITAN_API_TOKEN" --requests 50 --concurrency 2 --timeout 60
```

The server health endpoint distinguishes process/checkpoint readiness from quality validation. A loaded checkpoint is not considered quality-validated merely because the HTTP server is responding.

Video preprocessing uses ffprobe to determine clip duration and samples frames across the full duration, rather than taking only the opening frames.
### Human review gate for datasets marked other-reviewed

The other-reviewed rights basis now requires a completed review record with approved status, reviewer, ISO-8601 review time, and scope. For example:

```bash
python -m titan_core.prepare_data --source ./training_text --rights-basis other-reviewed --rights-review-status approved --rights-reference "review-ticket-2026-001" --rights-reviewer "data-review-owner" --rights-reviewed-at "2026-12-28T12:00:00Z" --rights-review-scope "license, privacy, and consent audit" --source-description "Reviewed bilingual training corpus" --languages fa,en
```

This is an audit trail, not legal advice or independent proof that the data is lawful to use. The reviewer must actually complete the review before marking it approved.
Multimodal training writes two distinct artifacts: the latest checkpoint (with optimizer and RNG state, used with --resume) and a best-validation inference checkpoint (default filename ends in .best.pt). Do not use the inference-only best checkpoint for resuming optimizer training.
### A larger from-scratch base-model training profile

The default 4-layer/256-hidden model is intended for smoke tests and small experiments, not as the final assistant. After validating the data and profiling available GPU memory, a first larger experiment can be configured explicitly:

```bash
python -m titan_core.train --corpus data/titan-corpus.u16 --manifest data/titan-corpus.u16.manifest.json --tokenizer data/titan-bpe.json --output artifacts/titan-base-large.pt --steps 100000 --warmup-steps 2000 --learning-rate 3e-4 --min-lr 3e-5 --layers 12 --heads 12 --embedding 768 --block-size 1024 --batch-size 1 --gradient-accumulation-steps 16 --eval-every 500 --save-every 500 --device cuda
```

This is a configurable research-scale starting point, not a validated frontier model or a guarantee that it fits a particular GPU. Profile memory and throughput first; increase context, batch, or model size only after measured capacity. Training at this scale requires a substantial, rights-cleared corpus and a dedicated GPU host; Render Free and an Android phone are not suitable for this pretraining run.
Base pretraining also keeps a separate best-validation checkpoint (default suffix .best.pt) alongside the latest resumable checkpoint. The latest checkpoint preserves optimizer/RNG state; the best checkpoint is suitable for evaluation, instruction fine-tuning, and multimodal initialization.
During multimodal training, decoded image/audio/video tensors are held in a bounded in-process LRU cache to avoid repeatedly invoking Pillow/FFmpeg for the same examples. The cache is intentionally bounded; large corpora may benefit from a separately prepared on-disk feature cache in a later optimization.