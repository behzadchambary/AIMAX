"""Multimodal transport adapters for AIMAX TITAN.

The adapters use explicit OpenAI-compatible endpoints. They never claim a
capability is live unless the matching endpoint and model are configured.
"""
from __future__ import annotations

import base64
import os
import subprocess
import tempfile
from pathlib import Path

import requests


class MediaNotConfigured(RuntimeError):
    pass


class MediaProviderError(RuntimeError):
    pass


def _post_url(url: str, *, payload=None, files=None, headers=None, timeout=120):
    if not url or not url.startswith(("https://", "http://")):
        raise MediaNotConfigured("آدرس سرویس چندرسانه‌ای در تنظیمات سرور تعریف نشده است.")
    request_headers = dict(headers or {})
    key = os.getenv("AIMAX_TITAN_API_KEY", "").strip() or os.getenv("AIMAX_AI_API_KEY", "").strip()
    if key:
        request_headers["Authorization"] = f"Bearer {key}"
    try:
        response = requests.post(url, json=payload, files=files, headers=request_headers,
                                 timeout=(10, max(5, min(int(timeout), 240))))
        response.raise_for_status()
        return response
    except requests.RequestException as exc:
        raise MediaProviderError("ارتباط با سرویس چندرسانه‌ای برقرار نشد.") from exc


def transcribe_audio(data: bytes, filename: str, content_type: str) -> dict:
    if not data or len(data) > 20 * 1024 * 1024:
        raise ValueError("حجم فایل صوتی باید کمتر از ۲۰ مگابایت باشد.")
    url = os.getenv("AIMAX_TITAN_TRANSCRIPTION_URL", "").strip()
    model = os.getenv("AIMAX_TITAN_TRANSCRIPTION_MODEL", "").strip()
    if not url or not model:
        raise MediaNotConfigured("تبدیل گفتار به متن فعال نیست؛ نشانی و مدل سرویس transcription را در تنظیمات سرور وارد کنید.")
    response = _post_url(url, files={"file": (Path(filename).name, data, content_type or "application/octet-stream")},
                         payload=None, headers={}, timeout=180)
    try:
        result = response.json()
        text = result.get("text") or result.get("transcript")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("empty transcription")
        return {"text": text.strip(), "model": model}
    except (ValueError, AttributeError) as exc:
        raise MediaProviderError("پاسخ سرویس تبدیل گفتار به متن معتبر نیست.") from exc


def synthesize_speech(text: str, voice: str = "") -> tuple[bytes, str, str]:
    url = os.getenv("AIMAX_TITAN_SPEECH_URL", "").strip()
    model = os.getenv("AIMAX_TITAN_SPEECH_MODEL", "").strip()
    if not url or not model:
        raise MediaNotConfigured("تولید گفتار فعال نیست؛ نشانی و مدل سرویس speech را در تنظیمات سرور وارد کنید.")
    payload = {"model": model, "input": text, "voice": voice or os.getenv("AIMAX_TITAN_SPEECH_VOICE", "alloy"),
               "response_format": "mp3"}
    response = _post_url(url, payload=payload, timeout=180)
    if not response.content or len(response.content) > 20 * 1024 * 1024:
        raise MediaProviderError("فایل صوتی خروجی خالی یا بیش از حد بزرگ است.")
    return response.content, response.headers.get("Content-Type", "audio/mpeg"), model


def extract_video_frames(data: bytes, filename: str, max_frames: int = 6) -> list[str]:
    if not data or len(data) > 80 * 1024 * 1024:
        raise ValueError("حجم ویدئو باید کمتر از ۸۰ مگابایت باشد.")
    frames = max(1, min(int(max_frames), 6))
    with tempfile.TemporaryDirectory(prefix="aimax-video-") as directory:
        source = Path(directory) / ("input" + (Path(filename).suffix.lower() or ".mp4"))
        source.write_bytes(data)
        pattern = str(Path(directory) / "frame-%02d.jpg")
        try:
            subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", "-i", str(source),
                 "-vf", f"fps=1/5,scale=768:-2", "-frames:v", str(frames),
                 "-q:v", "5", pattern],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=45,
            )
        except FileNotFoundError as exc:
            raise MediaNotConfigured("برای درک ویدئو باید FFmpeg روی سرور نصب باشد.") from exc
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise ValueError("خواندن فریم‌های ویدئو ناموفق بود؛ قالب ویدئو را بررسی کنید.") from exc
        paths = sorted(Path(directory).glob("frame-*.jpg"))
        if not paths:
            raise ValueError("هیچ فریم قابل‌خواندنی از ویدئو استخراج نشد.")
        output = []
        for path in paths:
            raw = path.read_bytes()
            if len(raw) > 2 * 1024 * 1024:
                continue
            output.append("data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii"))
        if not output:
            raise ValueError("فریم‌های ویدئو از حد مجاز بزرگ‌تر هستند.")
        return output


def realtime_session() -> dict:
    url = os.getenv("AIMAX_TITAN_REALTIME_URL", "").strip()
    model = os.getenv("AIMAX_TITAN_REALTIME_MODEL", "").strip()
    if not url or not model:
        raise MediaNotConfigured("مکالمه زنده فعال نیست؛ سرویس realtime در تنظیمات سرور تعریف نشده است.")
    response = _post_url(url, payload={"model": model, "voice": os.getenv("AIMAX_TITAN_SPEECH_VOICE", "alloy")},
                         timeout=30)
    try:
        payload = response.json()
        secret = (payload.get("client_secret") or {}).get("value")
        if not secret:
            raise ValueError("missing ephemeral client secret")
        return {"session": payload, "model": model}
    except (ValueError, AttributeError) as exc:
        raise MediaProviderError("سرویس realtime اعتبار نشست موقت را برنگرداند.") from exc
