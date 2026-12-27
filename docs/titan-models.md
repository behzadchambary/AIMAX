# TITAN local model manifest and license review

This is the initial candidate stack for the first real AIMAX-owned inference node. The weights are third-party open-weight checkpoints running on AIMAX-controlled hardware; AIMAX's fine-tuned text adapter and product orchestration remain our own. Do not describe the foundation weights as trained from scratch by AIMAX.

| TITAN capability | Initial candidate | License / conditions | Notes |
|---|---|---|---|
| Text / reasoning | `Qwen/Qwen3-8B-GGUF`, `Q4_K_M` | Apache 2.0 | 8B multilingual model; model card lists 100+ languages and a 5.03 GB Q4_K_M file. Good initial Persian/English baseline, not a frontier-scale guarantee. |
| Vision / multi-image | `Qwen/Qwen3-VL-8B-Instruct` | Apache 2.0 | Transformers image-text model; supports image understanding and video-oriented visual reasoning. Validate the exact processor/template and VRAM use. |
| Audio transcription | `Systran/faster-whisper-large-v3` | MIT | CTranslate2 model card lists 100 languages; model files are about 3.09 GB. |
| Persian speech output | `alifthi/persian-TTS` | CC BY 4.0; attribution required | Persian VITS, 7 speakers, 22.05 kHz. Uses Piper-compatible ONNX and espeak-ng Persian phonemization. Keep the required credit line and review model limitations. |
| Image generation | `black-forest-labs/FLUX.2-klein-4B` | Apache 2.0 | 4B image model, four-step generation/editing, Apache 2.0, and roughly 13 GB VRAM for the published configuration. It is suitable for local commercial deployment under Apache 2.0. |
| Music generation | `stabilityai/stable-audio-3-small-music` | Stability AI Community License | 433M parameters, up to 120 seconds. Community commercial use is free below USD 1M annual revenue; above that threshold an Enterprise license is required. Review the current license and register if required. |

## Provisioning commands

Run these commands on a staging machine with sufficient disk and network access. They download weights only; all inference happens offline on the AIMAX GPU node.

```bash
python tools/download_titan_models.py --role text --repo-id Qwen/Qwen3-8B-GGUF
python tools/download_titan_models.py --role vision --repo-id Qwen/Qwen3-VL-8B-Instruct
python tools/download_titan_models.py --role whisper --repo-id Systran/faster-whisper-large-v3
python tools/download_titan_models.py --role tts --repo-id alifthi/persian-TTS
python tools/download_titan_models.py --role image --repo-id black-forest-labs/FLUX.2-klein-4B
python tools/download_titan_models.py --role music --repo-id stabilityai/stable-audio-3-small-music --destination ./models/hf-cache/hub
```

The selected FLUX.2 Klein 4B weights are open under Apache 2.0. Keep inference local; the fact that the model publisher also offers hosted API endpoints does not mean AIMAX uses them.

Expected local paths:
- `models/text/Qwen3-8B-Q4_K_M.gguf`
- `models/vision/` (Transformers model snapshot)
- `models/whisper/` (faster-whisper snapshot)
- `models/tts/onnx/model.onnx.json` and `models/tts/onnx/model.onnx`
- `models/image/model_index.json` (Diffusers snapshot)
- `models/hf-cache/hub/` (Stable Audio 3 cache)

The default text downloader filters the Q4_K_M file so it does not fetch every quantization variant. Confirm the actual downloaded file names and SHA-256 checksums before mounting the model volume. For Stable Audio, the cache is downloaded to `models/hf-cache/hub`. The Compose stack copies it once into the writable `titan-data/hf-cache/hub` runtime cache before starting TITAN; model weights remain read-only under `models`. If you update the Stable Audio snapshot, remove `titan-data/hf-cache/hub/models--stabilityai--stable-audio-3-small-music` and restart the stack to refresh the copy.

## Hardware sizing

The combined model set is substantially larger than a normal web application. The 8B vision model, 4B image model, text model, audio models, KV cache, activations and concurrent requests all compete for memory. For a first all-capability single-node test, plan for a modern NVIDIA GPU with around 80 GB VRAM, 64–128 GB system RAM and at least 100 GB fast local NVMe. These are planning estimates, not a guaranteed minimum; exact requirements depend on quantization, dtype, context length, CPU offload and concurrency. The app serializes generation per modality but does not yet have a distributed GPU scheduler or a production job queue.

Stable Audio 3 Small-Music can run on CPU according to its project documentation; GPU remains available for other models. The Persian TTS adapter can use ONNX Runtime CUDA when that provider is installed, otherwise it uses CPU.

## License and quality gates

- Keep each model's LICENSE, model card, source URL, revision and SHA-256 in the deployment inventory.
- Preserve the Persian TTS CC BY attribution in AIMAX's About / Credits page.
- Register commercial use with Stability AI before shipping Stable Audio in AIMAX. Review the current Community License threshold again before AIMAX revenue grows beyond USD 1M. Do not use Stable Audio model outputs to train or improve an AIMAX foundation model; the license restricts that use.
- Test Persian dialects, names, numbers, code-switching, long prompts and audio quality with human reviewers.
- A model card's claims are not AIMAX benchmark results. Do not advertise global-leading performance until AIMAX's own evaluations support it.
