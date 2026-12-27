# AIMAX TITAN architecture

TITAN is reserved exclusively for the main AIMAX AI chat and the authorized admin assistant. Product tools and their specialist assistants are outside the TITAN execution path and must use their own independent engines.

Production uses strict `AIMAX_TITAN_ENGINE=self_hosted` mode:
- Local GGUF + llama.cpp for text reasoning.
- Local Transformers vision model for single/multi-image analysis.
- Local faster-whisper for audio transcription and video audio tracks.
- Local Transformers TTS for speech generation.
- Local Diffusers for image generation.
- Local MusicGen for music generation.
- Local FFmpeg for video frame and audio extraction.
- No external AI inference APIs, no AI API keys and no silent provider fallback.

The complete multimodal and GPU deployment guide is in [titan-self-hosted-deployment.md](titan-self-hosted-deployment.md). It documents model directory variables, no-token model artifact provisioning, CUDA Docker build, GPU Compose deployment, operational requirements and the remaining acceptance gates.

## Important deployment boundary

The repository now contains native local adapters and an NVIDIA GPU deployment recipe. It does not contain model weights and does not provision or pay for a GPU host. The standard Render Blueprint is still a CPU web service; it is not a GPU cluster. Actual inference becomes ready only after the selected, license-reviewed model files are provisioned on a compatible host and every modality passes a real hardware smoke test.

Full-duplex low-latency voice, distributed GPU scheduling, production queues/batching and training a new AIMAX foundation model remain separate future milestones. Turn-based microphone -> local transcription -> chat -> local speech is the currently implemented voice interaction path.
