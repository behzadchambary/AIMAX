"""Local-only multimodal adapters for AIMAX TITAN.

All model inference is performed from locally provisioned model directories.
No API keys, remote inference URLs, or external AI service calls are used.
"""
from __future__ import annotations

import base64
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .titan_local_media import (
    LocalModalityNotConfigured, LocalModalityError, modality_status,
    analyze_images, transcribe_audio, synthesize_speech, generate_image,
    generate_music,
)

MediaNotConfigured = LocalModalityNotConfigured
MediaInferenceError = LocalModalityError


def extract_video_frames(data: bytes, filename: str, max_frames: int = 6) -> list[str]:
    if not data or len(data) > 80 * 1024 * 1024:
        raise ValueError("حجم ویدئو باید کمتر از ۸۰ مگابایت باشد.")
    frames = max(1, min(int(max_frames), 12))
    ffmpeg = os.getenv("FFMPEG_PATH") or shutil.which("ffmpeg")
    if not ffmpeg:
        raise MediaNotConfigured("برای پردازش ویدئو باید FFmpeg روی میزبان محلی نصب باشد.")
    with tempfile.TemporaryDirectory(prefix="aimax-video-") as directory:
        source = Path(directory) / ("input" + (Path(filename).suffix.lower() or ".mp4"))
        source.write_bytes(data)
        pattern = str(Path(directory) / "frame-%03d.jpg")
        sample_rate = "1/3"
        ffprobe = shutil.which("ffprobe")
        if ffprobe:
            try:
                probe = subprocess.run(
                    [ffprobe, "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=noprint_wrappers=1:nokey=1", str(source)],
                    check=True, capture_output=True, text=True, timeout=15,
                )
                duration_seconds = float(probe.stdout.strip())
                if duration_seconds > 0:
                    sample_rate = f"{min(1.0, max(0.02, frames / duration_seconds)):.6f}"
            except (subprocess.SubprocessError, ValueError):
                pass
        try:
            subprocess.run(
                [ffmpeg, "-nostdin", "-v", "error", "-i", str(source),
                 "-vf", f"fps={sample_rate},scale=1024:-2", "-frames:v", str(frames),
                 "-q:v", "4", pattern],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90,
            )
        except subprocess.CalledProcessError as exc:
            raise ValueError("استخراج فریم‌های ویدئو ناموفق بود؛ فایل را بررسی کنید.") from exc
        except subprocess.TimeoutExpired as exc:
            raise ValueError("پردازش ویدئو بیش از زمان مجاز طول کشید.") from exc
        paths = sorted(Path(directory).glob("frame-*.jpg"))
        if not paths:
            raise ValueError("هیچ فریم قابل‌خواندنی از ویدئو استخراج نشد.")
        output = []
        for path in paths:
            raw = path.read_bytes()
            if raw and len(raw) <= 2 * 1024 * 1024:
                output.append("data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii"))
        if not output:
            raise ValueError("فریم‌های ویدئو از حد مجاز بزرگ‌تر هستند.")
        return output


def analyze_video_audio(data: bytes, filename: str) -> dict:
    """Extract the video's audio track and transcribe it with local Whisper."""
    if not data or len(data) > 80 * 1024 * 1024:
        raise ValueError("حجم ویدئو معتبر نیست.")
    ffmpeg = os.getenv("FFMPEG_PATH") or shutil.which("ffmpeg")
    if not ffmpeg:
        raise MediaNotConfigured("برای استخراج صدای ویدئو باید FFmpeg نصب باشد.")
    with tempfile.TemporaryDirectory(prefix="aimax-video-audio-") as directory:
        source = Path(directory) / ("input" + (Path(filename).suffix.lower() or ".mp4"))
        target = Path(directory) / "audio.wav"
        source.write_bytes(data)
        try:
            subprocess.run(
                [ffmpeg, "-nostdin", "-v", "error", "-i", str(source),
                 "-vn", "-ac", "1", "-ar", "16000", "-t", "600", str(target)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90,
            )
        except subprocess.CalledProcessError as exc:
            # A video may legitimately have no audio stream.
            return {"text": "", "model": None, "audio_present": False}
        except subprocess.TimeoutExpired as exc:
            raise ValueError("استخراج صدای ویدئو بیش از زمان مجاز طول کشید.") from exc
        raw = target.read_bytes() if target.exists() else b""
        if not raw:
            return {"text": "", "model": None, "audio_present": False}
        result = transcribe_audio(raw, "video-audio.wav", "audio/wav")
        return {**result, "audio_present": True}


def realtime_session() -> dict:
    status = modality_status()
    if not (status["transcription"] and status["speech"]):
        raise MediaNotConfigured("مکالمه صوتی محلی به مدل گفتار به متن و مدل تولید گفتار نیاز دارد.")
    # This is a local turn-based voice session, not a low-latency duplex WebRTC stream.
    return {
        "mode": "local_turn_based_voice",
        "external_api": False,
        "transcription_model_ready": True,
        "speech_model_ready": True,
        "duplex_streaming": False,
    }
