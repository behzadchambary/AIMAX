# Third-party model and runtime notices for AIMAX TITAN

This file is an implementation inventory, not legal advice. Before production, retain the exact upstream license files and model-card revisions alongside the deployed model checksums.

## Qwen3-8B text model

- Upstream: https://huggingface.co/Qwen/Qwen3-8B-GGUF
- License: Apache License 2.0.
- AIMAX uses locally downloaded GGUF weights through llama.cpp. No hosted inference endpoint is used.

## Qwen3-VL-8B vision model

- Upstream: https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct
- License: Apache License 2.0.
- AIMAX uses local Transformers inference.

## faster-whisper Large-v3 speech recognition

- Upstream: https://huggingface.co/Systran/faster-whisper-large-v3
- License: MIT.
- AIMAX uses the CTranslate2 checkpoint locally.

## Persian VITS text-to-speech

- Upstream: https://huggingface.co/alifthi/persian-TTS
- Model license: Creative Commons Attribution 4.0 International (CC BY 4.0).
- Required attribution: Persian TTS by Ali Fathi.
- The model card identifies LibriTTS-R (CC BY 4.0) and FLEURS (CC BY 4.0) in its pretrained/training data attribution. Preserve the upstream attribution requirements.
- Inference uses the Piper Python runtime (`piper-tts`, GPL-3.0) with Piper-compatible ONNX phoneme conventions and espeak-ng Persian phonemization (GPL-3.0). Retain both licenses and comply with the applicable source-distribution obligations for any container or binary distribution.
- AIMAX's About page includes the model attribution.

## FLUX.2 Klein 4B image generation

- Upstream: https://huggingface.co/black-forest-labs/FLUX.2-klein-4B
- License: Apache License 2.0.
- AIMAX uses a local Diffusers pipeline.

## Stable Audio 3 Small-Music

- Upstream: https://huggingface.co/stabilityai/stable-audio-3-small-music
- License: Stability AI Community License, not Apache/MIT.
- Commercial use requires registration with Stability AI. Community commercial use is available to qualifying organizations below USD 1M annual revenue; above that threshold an Enterprise license is required.
- The license restricts using the model, derivative works, or outputs to create or improve a competing foundational generative model. Do not feed Stable Audio outputs into AIMAX foundation-model training.
- Preserve the current Community License, model card, and any registration confirmation in the release's compliance records.

## Runtime libraries

- llama.cpp / llama-cpp-python: retain their upstream MIT license notices.
- PyTorch, Transformers, Diffusers, faster-whisper, Piper, ONNX Runtime, FFmpeg and other installed packages have their own licenses. Generate and archive a complete SBOM and license report from the final container image before release.

## Release gate

A release must not ship until:
1. Every exact model revision and weight checksum is recorded.
2. Model and runtime license files are archived.
3. Required attributions are displayed in AIMAX and preserved in product documentation.
4. Stability AI commercial registration is complete if Stable Audio is used commercially.
5. The final container's third-party licenses and any GPL source-distribution obligations have been reviewed.
