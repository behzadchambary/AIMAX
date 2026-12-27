# TITAN local model manifest and license review

This is the initial candidate stack for the first real AIMAX-owned inference node. The weights are third-party open-weight checkpoints running on AIMAX-controlled hardware; AIMAX's fine-tuned text adapter and product orchestration remain our own. Do not describe the foundation weights as trained from scratch by AIMAX.

| TITAN capability | Initial candidate | License / conditions | Notes |
|---|---|---|---|
| Text / reasoning | `Qwen/Qwen3-8B-GGUF`, `Q4_K_M` | Apache 2.0 | 8B multilingual model; model card lists 100+ languages and a 5.03 GB Q4_K_M file. Good initial Persian/English baseline, not a frontier-scale guarantee. |
| Vision / multi-image | `Qwen/Qwen3-VL-8B-Instruct` | Apache 2.0 | Transformers image-text model; supports image understanding and video-oriented visual reasoning. Validate the exact processor/template and VRAM use. |
| Audio transcription | `Systran/faster-whisper-large-v3` | MIT | CTranslate2 model card lists 100 languages; model files are about 3.09 GB. |
| Persian speech output | `alifthi/persian-TTS` | CC BY 4.0; attribution required | Persian VITS, 7 speakers, 22.05 kHz. Uses Piper-compatible ONNX and espeak-ng Persian phonemization. Keep the required credit line and review model limitations. |
| Image generation | `black-forest-labs/FLUX.1-schnell` | Apache 2.0 | 12B image model, 1–4 steps. The Hugging Face repository is gated and requires accepting its access terms; the no-token downloader will not bypass that gate. Use only after access is granted and model files are staged locally. |
| Music generation | `stabilityai/stable-audio-3-small-music` | Stability AI Community License | 433M parameters, up to 120 seconds. Community commercial use is free below USD 1M annual revenue; above that threshold an Enterprise license is required. Review the current license and register if required. |

## Provisioning commands

Run these commands on a staging machine with sufficient disk and network access. They download weights only; all inference happens offline on the AIMAX GPU node.

```bash
python tools/download_titan_models.py --role text --repo-id Qwen/Qwen3-8B-GGUF
python tools/download_titan_models.py --role vision --repo-id Qwen/Qwen3-VL-8B-Instruct
python tools/download_titan_models.py --role whisper --repo-id Systran/faster-whisper-large-v3
python tools/download_titan_models.py --role tts --repo-id alifthi/persian-TTS
python tools/download_titan_models.py --role image --repo-id black-forest-labs/FLUX.1-schnell
python tools/download_titan_models.py --role music --repo-id stabilityai/stable-audio-3-small-music --destination ./models/hf-cache/hub
```

The FLUX repository is gated: accept its access terms in a browser first. If you do not want to grant Hugging Face account access, select another license-reviewed local Diffusers checkpoint and configure the same image model path. Never paste an access token into the repository or application environment.

Expected local paths:
- `models/text/Qwen3-8B-Q4_K_M.gguf`
- `models/vision/` (Transformers model snapshot)
- `models/whisper/` (faster-whisper snapshot)
- `models/tts/config.json` and `models/tts/onnx/model.onnx`
- `models/image/model_index.json` (Diffusers snapshot)
- `models/hf-cache/hub/` (Stable Audio 3 cache)

The default text downloader filters the Q4_K_M file so it does not fetch every quantization variant. Confirm the actual downloaded file names and SHA-256 checksums before mounting the model volume.

## Hardware sizing

The combined model set is substantially larger than a normal web application. The 8B vision model, 12B image model, text model, audio models, KV cache, activations and concurrent requests all compete for memory. For a first all-capability single-node test, plan for a modern NVIDIA GPU with around 80 GB VRAM, 64–128 GB system RAM and at least 100 GB fast local NVMe. These are planning estimates, not a guaranteed minimum; exact requirements depend on quantization, dtype, context length, CPU offload and concurrency. The app serializes generation per modality but does not yet have a distributed GPU scheduler or a production job queue.

Stable Audio 3 Small-Music can run on CPU according to its project documentation; GPU remains available for other models. The Persian TTS adapter can use ONNX Runtime CUDA when that provider is installed, otherwise it uses CPU.

## License and quality gates

- Keep each model's LICENSE, model card, source URL, revision and SHA-256 in the deployment inventory.
- Preserve the Persian TTS CC BY attribution in AIMAX's About / Credits page.
- Review Stability AI's current Community License threshold again before AIMAX revenue grows beyond the stated limit.
- Test Persian dialects, names, numbers, code-switching, long prompts and audio quality with human reviewers.
- A model card's claims are not AIMAX benchmark results. Do not advertise global-leading performance until AIMAX's own evaluations support it.
