# AIMAX TITAN — self-hosted AI core

## Product rule

The production target is a single AIMAX-owned AI runtime. AIMAX must not require third-party AI API keys or send prompts, files, audio, images, or video to external inference APIs. In strict mode, external provider routing and remote media adapters are disabled. The application reports an unavailable local model honestly; it never silently falls back to a paid API.

The application code, model artifact, model-serving runtime, retrieval/index data, modality adapters, job orchestration and operational controls are separate modules of one AIMAX platform. They share the TITAN identity and policy boundary.

## Implemented native text runtime

`aimax/titan_local.py` provides native GGUF inference through `llama-cpp-python`:

- Loads a GGUF file from an absolute path on storage controlled by AIMAX.
- Keeps the model loaded in-process and reuses the runtime for later requests.
- Supports bounded context, CPU threads, batch size and GPU offload settings.
- Does not make outbound inference requests and does not read AI API keys.
- Returns explicit configuration/runtime errors if the model, native runtime or hardware is unavailable.

Install the optional native dependency on the machine that hosts inference:

```bash
pip install -r requirements-selfhosted.txt
```

Set these environment variables on the inference host:

- `AIMAX_TITAN_ENGINE=self_hosted`
- `AIMAX_TITAN_MODEL_PATH=/absolute/path/to/your-model.gguf`
- `AIMAX_TITAN_LOCAL_CONTEXT=8192`
- `AIMAX_TITAN_GPU_LAYERS=0` for CPU, or a supported offload value on a compatible GPU host.
- `AIMAX_TITAN_CPU_THREADS=4`
- `AIMAX_TITAN_BATCH_SIZE=512`

The model file is a separately provisioned artifact. Do not commit large model weights to Git. Select a model whose license permits the intended commercial use, verify its provenance, and benchmark it before release.

## Runtime selection

- `self_hosted`: strict mode. Only the local GGUF runtime can answer text requests. No API-key/provider fallback is permitted. Remote transcription, speech, realtime, image and music endpoints are blocked. Image input is rejected until a local vision adapter is installed.
- `hybrid`: legacy compatibility mode for existing development/tests only. It can use the older provider router. It is not the production target and must not be enabled in the production environment.

Render Blueprint sets `AIMAX_TITAN_ENGINE=self_hosted`. The model path must be configured only after a persistent model volume and compatible compute host are provisioned. The current standard Render web service definition does not provision a GPU or a model volume; therefore the local model will not become ready merely by deploying this code. Do not claim production AI inference is active until a real model file is mounted and a successful inference smoke test is completed.

## Current implementation boundary

Implemented now:
- Shared TITAN brain for main chat, tool specialists and admin assistant.
- Native local GGUF text inference adapter.
- Strict no-external-inference mode and no API-key fallback.
- Explicit readiness/status reporting and truthful unsupported-modality responses.
- Tests that prove local inference selection, API-router bypass and remote-media blocking.

Not yet implemented:
- AIMAX-owned pretrained foundation model weights or pretraining pipeline.
- Local vision / multi-image model and image preprocessing adapter.
- Local speech recognition, speech synthesis and realtime duplex audio.
- Local video audio-visual temporal reasoning.
- Local image/music generation models and execution workers.
- Distributed GPU scheduling, batching, queue workers, multi-node serving, model registry and rolling model updates.
- Full retrieval pipeline with local embeddings, reranking and grounded citations.

The current native adapter is an inference runtime, not a newly trained frontier model. It can run a properly licensed GGUF model chosen by AIMAX, but the code itself does not create frontier-level model weights. Competing globally requires substantial GPU compute, licensed data, research, model training, safety work and independent evaluations.

## Hardware and cost reality

A model's RAM/VRAM requirement depends on parameter count, quantization, context length and concurrency. CPU inference can be slow; useful multi-user service generally requires GPU memory, batching and queue controls. A standard low-cost web dyno is not a suitable training or high-throughput inference cluster. Keep the web/API tier separate from the model-serving compute tier while keeping both under AIMAX operational control and private networking.

No model weights are bundled in this repository. No paid GPU, persistent disk, or external provider is silently provisioned by this change.

## Quality gates before production

1. Confirm model license, source, checksum and supported commercial use.
2. Mount model weights read-only and restrict model filesystem access.
3. Run Persian/English reasoning, coding, math, instruction-following and long-context tests.
4. Add human-reviewed vision/audio/video benchmarks before advertising those modalities.
5. Measure first-token latency, tokens/sec, p50/p95 latency, memory, concurrency and crash recovery.
6. Add rate limits, per-user quotas, abuse controls, audit logs and request cancellation.
7. Keep model version, tokenizer/chat template, quantization and runtime version pinned and reproducible.
8. Do not promote a release based only on smoke-test pass rates; require expert review and safety evaluation.

## Migration policy

The previous compatible-provider router remains in code temporarily for backwards-compatible tests and development. Production configuration is strict self-hosted and does not include third-party AI API-key environment variables. Remove the legacy router only after all existing test/development workflows and any required migration are complete, without breaking AIMAX features.
