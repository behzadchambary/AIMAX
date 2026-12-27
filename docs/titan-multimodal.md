# AIMAX TITAN multimodal integration

This branch exposes explicit multimodal HTTP adapters. A capability is active only when its matching provider configuration is present; the chat model alone is not treated as an image, audio, video, or music engine.

## Runtime settings

Set secrets and provider endpoints in Render Environment, never in Git:
- `AIMAX_TITAN_BASE_URL`, `AIMAX_TITAN_API_KEY`, `AIMAX_TITAN_MODEL`: OpenAI-compatible chat/vision endpoint and model.
- `AIMAX_TITAN_VISION_ENABLED=true`: explicit opt-in only after confirming the selected model accepts image_url blocks.
- `AIMAX_TITAN_TRANSCRIPTION_URL`, `AIMAX_TITAN_TRANSCRIPTION_MODEL`: multipart OpenAI-compatible audio transcription endpoint.
- `AIMAX_TITAN_SPEECH_URL`, `AIMAX_TITAN_SPEECH_MODEL`, optional `AIMAX_TITAN_SPEECH_VOICE`: speech endpoint returning audio bytes.
- `AIMAX_TITAN_REALTIME_URL`, `AIMAX_TITAN_REALTIME_MODEL`: endpoint implementing the ephemeral realtime client-secret contract.
- `AIMAX_TITAN_IMAGE_URL`, `AIMAX_TITAN_IMAGE_MODEL`: image-generation endpoint returning `data[0].b64_json`.
- `AIMAX_TITAN_MUSIC_URL`, `AIMAX_TITAN_MUSIC_MODEL`: music-generation endpoint returning audio bytes or `audio_base64` JSON.
- `FFMPEG_PATH`: optional absolute path to the FFmpeg executable. FFmpeg must be installed in the runtime image for video frame sampling.

The audio and realtime endpoints are explicit provider contracts. Verify request/response compatibility with the chosen provider before enabling them. Never expose the long-lived provider API key to the browser; the realtime endpoint must return a short-lived client secret.

## Authenticated APIs

- `POST /api/titan/vision/multi`: JSON `{prompt, images:[data:image/... base64]}`, up to six images.
- `POST /api/titan/audio/transcribe`: multipart field `file`; returns transcript text.
- `POST /api/titan/audio/speech`: JSON `{text, voice?}`; returns an audio attachment.
- `POST /api/titan/video/analyze`: multipart `file` and optional `prompt`; samples up to six frames using FFmpeg and sends them to the vision model.
- `POST /api/titan/realtime/session`: returns provider-issued ephemeral session credentials to an authenticated user.\n- `POST /api/titan/image/generate`: JSON `{prompt, size?}`; expects a provider `b64_json` image response.\n- `POST /api/titan/music/generate`: JSON `{prompt, duration?, format?}`; expects audio bytes or an `audio_base64` JSON response.

All endpoints require an authenticated AIMAX account and CSRF protection. Image and video text analysis is grounded only in supplied pixels. Video analysis currently samples frames; it does not analyze the video's audio track or every frame. Uploaded media is not executed.

## Current limitations

Image and music generation adapters and authenticated APIs are implemented, but they require compatible external generation endpoints. Persistent generated-artifact delivery and a full browser WebRTC live-call client are not implemented. Studio-specific generation UI and an audio/video synchronized model pipeline remain follow-up work. Do not advertise a provider-backed capability as available until its matching endpoint is configured and end-to-end tested. File analysis supports the document formats listed in `aimax/titan_files.py`.
