# AIMAX TITAN — central chat and admin brain with local multimodal models

## Scope boundary

TITAN is used only by:
1. The main AIMAX AI chat.
2. The authorized administrator assistant and admin-only AI assistance routes.

TITAN does not power the 28 product tools, their specialist assistants, their build pipelines, or their execution engines. The tool assistant endpoint deliberately returns `specialist_engine_not_configured` until an independent tool-specific runtime is installed. No tool request is silently routed into TITAN.

## No external AI API dependency

Production mode is `AIMAX_TITAN_ENGINE=self_hosted`. In this mode:
- Text inference runs through local GGUF weights and llama.cpp.
- Vision, speech recognition, speech generation, image generation and music generation load model directories from local storage.
- Video is processed locally with FFmpeg, local vision and local speech recognition.
- No AI API key is read or sent. No remote inference endpoint is called.
- The external provider router has been removed from the TITAN code path and its module is no longer part of the application. No API-key fallback exists.

Model artifact downloads are a separate provisioning operation. `tools/download_titan_models.py` downloads public model files without a token. Downloading weights is not remote inference. Review model licenses, acceptable use, model provenance and checksums before commercial use. Stable Audio commercial use requires registration; its Community License is limited to organizations below USD 1M annual revenue and restricts using its outputs to train competing foundation models. Gated repositories are not supported by the no-token downloader.

## Model directories and environment

All paths must be absolute paths on the local inference host. Keep model weights outside Git.

| Role | Environment variable | Runtime |
|---|---|---|
| Text / reasoning | `AIMAX_TITAN_MODEL_PATH` | llama.cpp GGUF |
| Vision / multi-image | `AIMAX_TITAN_VISION_MODEL_PATH` | Transformers vision-language model |
| Audio transcription | `AIMAX_TITAN_WHISPER_MODEL_PATH` | faster-whisper / CTranslate2 |
| Persian text to speech | `AIMAX_TITAN_TTS_MODEL_PATH` | Piper-compatible Persian VITS ONNX |
| Image generation | `AIMAX_TITAN_IMAGE_MODEL_PATH` | Diffusers local text-to-image pipeline |
| Music generation | `AIMAX_TITAN_MUSIC_MODEL_PATH` | Stable Audio 3 Small-Music local cache |

Additional tuning:
- `AIMAX_TITAN_LOCAL_CONTEXT`, `AIMAX_TITAN_GPU_LAYERS`, `AIMAX_TITAN_CPU_THREADS`, `AIMAX_TITAN_BATCH_SIZE`
- `AIMAX_TITAN_WHISPER_COMPUTE_TYPE`
- `FFMPEG_PATH`

The vision directory must contain a Transformers-compatible image-to-text / vision-language model. Whisper must be a faster-whisper/CTranslate2 model directory, not an arbitrary Transformers checkpoint. TTS must contain the local Persian Piper-compatible VITS ONNX graph and `onnx/model.onnx.json`. Image generation must be a Diffusers text-to-image pipeline. Music uses the Stable Audio 3 Small-Music checkpoint staged in the local Hugging Face cache. A directory existing alone is not proof of compatibility; run the smoke tests on the exact selected model before enabling it.

## Provisioning public model artifacts

Install the model provisioning dependencies on a secure model staging machine:

```bash
pip install -r requirements-titan-gpu.txt
python tools/download_titan_models.py --role text --repo-id Qwen/Qwen3-8B-GGUF
python tools/download_titan_models.py --role vision --repo-id Qwen/Qwen3-VL-8B-Instruct
python tools/download_titan_models.py --role whisper --repo-id Systran/faster-whisper-large-v3
python tools/download_titan_models.py --role tts --repo-id alifthi/persian-TTS
python tools/download_titan_models.py --role image --repo-id black-forest-labs/FLUX.2-klein-4B
python tools/download_titan_models.py --role music --repo-id stabilityai/stable-audio-3-small-music --destination ./models/hf-cache/hub
```

These are the initial candidate model IDs recorded in `docs/titan-models.md`. Review the current licenses and model cards before provisioning. The Persian TTS model has a required attribution notice. Stable Audio 3 Community License commercial use is subject to its annual revenue threshold. Do not claim frontier-level quality until AIMAX's own representative tests and human review support it.

For GGUF text models, place the actual `.gguf` file at the path configured by `AIMAX_TITAN_MODEL_PATH`; a repository folder is not itself a GGUF file.

## GPU node deployment

A CUDA container and NVIDIA Docker Compose deployment are included:
- `Dockerfile.titan-gpu`
- `compose.titan-gpu.yaml`
- `.env.titan-gpu.example`
- `requirements-titan-gpu.txt`

Host prerequisites:
1. Linux host with a supported NVIDIA GPU and compatible NVIDIA driver.
2. Docker Engine and NVIDIA Container Toolkit.
3. Enough VRAM for all simultaneously loaded models, KV cache, image/video batch sizes and concurrent requests.
4. Fast local NVMe storage for model artifacts and persistent application data.
5. A supported CUDA/PyTorch/llama.cpp build combination.

Provision `.env.titan-gpu` from the example, put the reviewed model folders under `./models`, then build and start:

```bash
docker compose --env-file .env.titan-gpu -f compose.titan-gpu.yaml build
docker compose --env-file .env.titan-gpu -f compose.titan-gpu.yaml up -d
docker compose --env-file .env.titan-gpu -f compose.titan-gpu.yaml logs -f

After the local model snapshots are mounted and the GPU container is healthy, run the real acceptance smoke test inside the container:

```bash
docker compose --env-file .env.titan-gpu -f compose.titan-gpu.yaml exec aimax-titan-gpu python tools/smoke_test_titan_multimodal.py --confirm-cost
```

This loads the configured models and performs text, vision, Persian TTS, speech recognition, image generation, music generation and video analysis. It consumes real GPU/CPU time and is intentionally not run by CI, which has no model weights or GPU.
```

The service binds to loopback on port 10000 by default; do not expose the Flask/Gunicorn admin surface directly to the public internet without a reverse proxy, TLS, firewall, authentication and rate limits. The Compose file requests all available GPUs and mounts model weights read-only. A one-shot initialization container copies the Stable Audio cache into the writable persistent runtime volume; this avoids writing cache metadata beside read-only model weights. A single Gunicorn worker is intentional: it avoids loading a full copy of every large model in multiple worker processes. A shared admission lock serializes model loading and inference across all TITAN modalities to prevent overlapping GPU allocations. This first node is a single-host inference deployment, not a distributed GPU cluster.

The normal `render.yaml` web service is a CPU web deployment and does not provision NVIDIA GPU hardware or model volumes. It cannot be treated as the completed GPU runtime. Use the included GPU host deployment for actual local inference, or separately provision a GPU-capable host and integrate it through a private network before switching production traffic. No paid GPU host has been created or billed by these repository changes.

## Voice and video behavior

- Chat voice currently supports turn-based voice conversation: browser microphone recording -> local Whisper transcription -> TITAN text response -> local TTS playback.
- `live_voice` (full-duplex low-latency streaming/WebRTC) remains false. It is not advertised as complete.
- Video analysis extracts sampled frames and the audio track locally, then combines local vision observations and local Whisper transcript. It does not claim to inspect every frame or infer audio when the file has no audio track.
- Image and multi-image analysis run through the local vision model.
- Persian TTS uses a local Piper-compatible ONNX model and returns WAV. Stable Audio 3 Small-Music generates up to 120 seconds and currently returns WAV. MP3/OGG encoding is not claimed until a local encoder path is added and tested.

## Operational safety and quality gates

Before production:
1. Pin exact model revisions and record SHA-256 checksums.
2. Review license, provenance, commercial use, attribution and acceptable-use terms for every model.
3. Verify that every model loads with `local_files_only` and that no runtime code attempts a download.
4. Run Persian and English human-reviewed text, vision, transcription, TTS, image and music evaluations.
5. Measure GPU VRAM, CPU RAM, latency, throughput, concurrency, cold start and crash recovery.
6. Add request queues, per-user quotas, cancellation, model unload/eviction and GPU admission control before multi-user scale.
7. Keep user uploads and model weights on encrypted persistent storage with explicit retention and deletion.
8. Keep TITAN admin proposals separate from execution. Every privileged action still requires server-side authorization, confirmation and audit logs.

## Current implementation boundary

Implemented in this branch:
- Strict local text inference adapter.
- Local vision/multi-image adapter.
- Local Whisper transcription.
- Local TTS adapter.
- Local Diffusers image generation adapter.
- Local Stable Audio 3 Small-Music adapter.
- Local FFmpeg frame and audio extraction for video analysis.
- Turn-based microphone -> transcription -> chat -> speech flow.
- NVIDIA CUDA container and GPU Compose deployment.
- No-token public model artifact provisioning utility.
- Tool assistant route no longer calls TITAN; only main chat and admin modes are accepted.

Still requires real hardware/model artifacts and acceptance testing:
- Select, license-review, download and validate each exact model checkpoint.
- Build the CUDA image on a real NVIDIA host and run GPU inference for every modality.
- Validate Persian output quality, especially TTS and vision.
- Full-duplex WebRTC / streaming voice.
- Distributed GPU scheduling, batching, queues, model registry, monitoring and multi-node failover.
- Frontier-model pretraining or fine-tuning. The runtime does not train a new foundation model or magically make a downloaded model state-of-the-art.

A code-level green CI run does not mean model weights are installed or a GPU inference node is live.
