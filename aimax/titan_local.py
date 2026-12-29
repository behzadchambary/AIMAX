"""Native, self-hosted GGUF inference for AIMAX TITAN.

This runtime loads a model file mounted on infrastructure controlled by AIMAX.
It makes no outbound inference/API calls and never reads API credentials.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path
from urllib.parse import urlparse
import requests

from .titan_errors import LocalModelNotConfigured, LocalInferenceError
from .titan_gpu import gpu_inference_slot

_lock = threading.Lock()
_runtime = None
_runtime_key = None



def _settings():
    model_path = os.getenv("AIMAX_TITAN_MODEL_PATH", "").strip()
    if not model_path:
        return None
    path = Path(model_path).expanduser()
    if not path.is_absolute() or not path.is_file():
        return None
    try:
        context = max(2048, min(int(os.getenv("AIMAX_TITAN_LOCAL_CONTEXT", "8192")), 131072))
        gpu_layers = max(-1, min(int(os.getenv("AIMAX_TITAN_GPU_LAYERS", "-1")), 256))
        threads = max(1, min(int(os.getenv("AIMAX_TITAN_CPU_THREADS", str(os.cpu_count() or 4))), 128))
        batch = max(32, min(int(os.getenv("AIMAX_TITAN_BATCH_SIZE", "512")), 4096))
    except ValueError as exc:
        raise LocalModelNotConfigured("تنظیمات اجرای مدل محلی TITAN معتبر نیست.") from exc
    return {
        "path": str(path.resolve()),
        "context": context,
        "gpu_layers": gpu_layers,
        "threads": threads,
        "batch": batch,
    }


def _runtime_available() -> bool:
    try:
        import llama_cpp  # noqa: F401
        return True
    except (ImportError, OSError):
        return False


def _remote_settings():
    """Optional private endpoint for a model hosted on the owner's own device."""
    endpoint = os.getenv("AIMAX_TITAN_REMOTE_URL", "").strip().rstrip("/")
    token = os.getenv("AIMAX_TITAN_REMOTE_TOKEN", "").strip()
    if not endpoint and not token:
        return None
    parsed = urlparse(endpoint)
    if parsed.scheme != "https" or not parsed.netloc or not token:
        return None
    if len(token) < 32:
        return None
    return endpoint, token


def local_model_configured() -> bool:
    try:
        return (_settings() is not None and _runtime_available()) or _remote_settings() is not None
    except (LocalModelNotConfigured, OSError):
        return False


def local_model_status() -> dict:
    settings = _settings()
    runtime_available = _runtime_available()
    remote = _remote_settings()
    return {
        "configured": (settings is not None and runtime_available) or remote is not None,
        "runtime": "private_device_llama_server" if remote else ("llama.cpp" if settings else "not_configured"),
        "model_file_present": settings is not None,
        "runtime_installed": runtime_available,
        "private_device_connected": remote is not None,
        "device_hosted_model": bool(remote),
        "api_key_required": False,
        "outbound_inference_calls": False,
        "capabilities": ["text", "reasoning", "code"] if settings else [],
    }


def _get_runtime():
    global _runtime, _runtime_key
    settings = _settings()
    if settings is None:
        raise LocalModelNotConfigured(
            "مدل محلی TITAN نصب نشده است. فایل مدل GGUF را روی دیسک اختصاصی سرور قرار دهید و AIMAX_TITAN_MODEL_PATH را تنظیم کنید."
        )
    key = tuple(sorted(settings.items()))
    with _lock:
        if _runtime is not None and _runtime_key == key:
            return _runtime
        try:
            from llama_cpp import Llama
        except (ImportError, OSError) as exc:
            raise LocalModelNotConfigured(
                "موتور llama.cpp نصب نیست؛ وابستگی‌های requirements-selfhosted.txt را نصب کنید."
            ) from exc
        try:
            with gpu_inference_slot():
                _runtime = Llama(
                    model_path=settings["path"],
                    n_ctx=settings["context"],
                    n_gpu_layers=settings["gpu_layers"],
                    n_threads=settings["threads"],
                    n_batch=settings["batch"],
                    verbose=False,
                )
            _runtime_key = key
            return _runtime
        except Exception as exc:
            _runtime = None
            _runtime_key = None
            raise LocalInferenceError("بارگذاری مدل محلی TITAN ناموفق بود؛ فایل مدل و منابع سخت‌افزاری را بررسی کنید.") from exc


def local_chat_completion(messages, temperature=0.7):
    remote = _remote_settings()
    if remote is not None:
        endpoint, token = remote
        try:
            response = requests.post(
                endpoint + "/v1/chat/completions",
                headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
                json={"model": os.getenv("AIMAX_TITAN_REMOTE_MODEL", "titan-device"),
                      "messages": list(messages),
                      "temperature": max(0.0, min(float(temperature), 2.0)),
                      "max_tokens": max(64, min(int(os.getenv("AIMAX_TITAN_MAX_OUTPUT_TOKENS", "2048")), 8192))},
                timeout=(5, max(30, min(int(os.getenv("AIMAX_TITAN_REMOTE_TIMEOUT", "180")), 600))),
            )
            response.raise_for_status()
            payload = response.json()
            answer = payload["choices"][0]["message"]["content"]
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("empty response")
            return answer.strip(), "AIMAX private device model"
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            raise LocalInferenceError("ارتباط امن با مدل خصوصی دستگاه برقرار نشد؛ دستگاه، تونل امن و سرویس مدل را بررسی کنید.") from exc
    model = _get_runtime()
    try:
        with gpu_inference_slot():
            output = model.create_chat_completion(
                messages=list(messages),
                temperature=max(0.0, min(float(temperature), 2.0)),
                max_tokens=max(64, min(int(os.getenv("AIMAX_TITAN_MAX_OUTPUT_TOKENS", "4096")), 32768)),
            )
        answer = output["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("empty response")
        return answer.strip(), Path(_settings()["path"]).name
    except LocalModelNotConfigured:
        raise
    except Exception as exc:
        raise LocalInferenceError("اجرای استنتاج محلی TITAN ناموفق بود.") from exc
