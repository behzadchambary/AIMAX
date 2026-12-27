#!/usr/bin/env python3
"""Run real, local end-to-end TITAN modality smoke tests on the model host.

This loads actual model weights and consumes GPU/CPU compute. It never calls an
external inference API. Pass --confirm-cost before running.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def timed(results, name, fn):
    started = time.perf_counter()
    value = fn()
    results[name] = {"ok": True, "latency_seconds": round(time.perf_counter() - started, 2)}
    return value


def main():
    parser = argparse.ArgumentParser(description="Real local-only TITAN multimodal acceptance smoke test")
    parser.add_argument("--confirm-cost", action="store_true", help="Confirm model loading and GPU/CPU compute")
    parser.add_argument("--skip-video", action="store_true", help="Skip FFmpeg video assembly and analysis")
    args = parser.parse_args()
    if not args.confirm_cost:
        parser.error("Pass --confirm-cost to authorize local model inference and media generation.")

    os.environ["AIMAX_TITAN_ENGINE"] = "self_hosted"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

    from aimax.titan import titan_completion, titan_status
    from aimax.titan_local_media import (
        analyze_images, transcribe_audio, synthesize_speech,
        generate_image, generate_music,
    )
    from aimax.titan_media import extract_video_frames, analyze_video_audio

    status = titan_status({})
    if not status["model_configured"]:
        parser.error("Local text GGUF model or llama.cpp runtime is missing.")
    results = {"runtime": status["inference_runtime"], "modalities": status["local_modalities"], "tests": {}}

    text_answer, _ = timed(results["tests"], "text_chat", lambda: titan_completion([
        {"role": "user", "content": "به فارسی در یک جمله بگو TITAN به‌صورت محلی اجرا می‌شود."}
    ]))
    if not text_answer.strip():
        raise RuntimeError("Text chat returned an empty answer.")

    from PIL import Image, ImageDraw
    canvas = Image.new("RGB", (384, 256), (20, 45, 85))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((30, 30, 350, 220), outline=(90, 180, 255), width=8)
    draw.text((70, 105), "AIMAX TITAN LOCAL TEST", fill=(255, 255, 255))
    image_buffer = io.BytesIO()
    canvas.save(image_buffer, format="PNG")
    image_url = "data:image/png;base64," + base64.b64encode(image_buffer.getvalue()).decode("ascii")

    vision_answer, _ = timed(results["tests"], "vision", lambda: titan_completion([{
        "role": "user",
        "content": [
            {"type": "text", "text": "Describe this test image briefly."},
            {"type": "image_url", "image_url": {"url": image_url}},
        ],
    }]))
    if not vision_answer.strip():
        raise RuntimeError("Local vision returned an empty answer.")

    speech_bytes, _, _ = timed(results["tests"], "persian_tts", lambda: synthesize_speech(
        "سلام، این یک آزمایش محلی برای موتور هوش مصنوعی تایتان است.", "0"
    ))
    transcription = timed(results["tests"], "speech_recognition", lambda: transcribe_audio(
        speech_bytes, "titan-smoke.wav", "audio/wav"
    ))
    if not transcription["text"].strip():
        raise RuntimeError("Local speech recognition returned an empty transcript.")

    image_bytes, _, _ = timed(results["tests"], "image_generation", lambda: generate_image(
        "A premium abstract black, neon blue and deep purple geometric emblem, clean studio lighting",
        "512x512",
    ))
    if not image_bytes.startswith(b"\x89PNG"):
        raise RuntimeError("Local image generation did not return a PNG.")

    music_bytes, _, _ = timed(results["tests"], "music_generation", lambda: generate_music(
        "Short cinematic ambient instrumental with soft piano and warm strings", 5, "wav"
    ))
    if not music_bytes.startswith(b"RIFF"):
        raise RuntimeError("Local music generation did not return a WAV file.")

    if not args.skip_video:
        ffmpeg = os.getenv("FFMPEG_PATH") or "ffmpeg"
        with tempfile.TemporaryDirectory(prefix="aimax-titan-smoke-") as directory:
            video_path = Path(directory) / "smoke.mp4"
            audio_path = Path(directory) / "speech.wav"
            audio_path.write_bytes(speech_bytes)
            image_path = Path(directory) / "frame.png"
            image_path.write_bytes(image_buffer.getvalue())
            subprocess.run([
                ffmpeg, "-y", "-v", "error", "-loop", "1", "-i", str(image_path),
                "-i", str(audio_path), "-t", "4", "-shortest", "-pix_fmt", "yuv420p",
                "-c:v", "libx264", "-c:a", "aac", str(video_path),
            ], check=True, timeout=60)
            video_bytes = video_path.read_bytes()
            frames = timed(results["tests"], "video_frame_extraction", lambda: extract_video_frames(video_bytes, "smoke.mp4", 6))
            audio = timed(results["tests"], "video_audio_transcription", lambda: analyze_video_audio(video_bytes, "smoke.mp4"))
            video_answer, _ = timed(results["tests"], "video_understanding", lambda: titan_completion([{
                "role": "user",
                "content": [{"type": "text", "text": "Summarize these sampled video frames and this locally transcribed audio: " + audio.get("text", "")}] +
                           [{"type": "image_url", "image_url": {"url": frame}} for frame in frames],
            }]))
            if not video_answer.strip():
                raise RuntimeError("Local video understanding returned an empty answer.")

    results["summary"] = {
        "passed": len(results["tests"]),
        "all_local": True,
        "external_ai_api_calls": False,
        "gpu_available": results["modalities"].get("gpu_available", False),
    }
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
