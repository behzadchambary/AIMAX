"""Provider transport for the single AIMAX TITAN reasoning engine.

Supports OpenAI-compatible cloud endpoints and self-hosted inference servers
(including private-network hosts). The legacy AIMAX_AI_* variables remain supported.
"""
import os
from urllib.parse import urlparse

import requests


class ProviderNotConfigured(RuntimeError):
    pass


class ProviderError(RuntimeError):
    pass


def _setting(primary, legacy=""):
    return os.getenv(primary, "").strip() or (os.getenv(legacy, "").strip() if legacy else "")


def chat_completion(messages, temperature=0.7):
    base = _setting("AIMAX_TITAN_BASE_URL", "AIMAX_AI_BASE_URL").rstrip("/")
    key = _setting("AIMAX_TITAN_API_KEY", "AIMAX_AI_API_KEY")
    model = _setting("AIMAX_TITAN_MODEL", "AIMAX_AI_MODEL")
    runtime = os.getenv("AIMAX_TITAN_RUNTIME", "auto").strip().lower() or "auto"
    if not (base and model):
        raise ProviderNotConfigured(
            "موتور متنی TITAN پیکربندی نشده است. نشانی مدل و نام مدل را با "
            "AIMAX_TITAN_BASE_URL و AIMAX_TITAN_MODEL در تنظیمات سرور وارد کنید."
        )
    parsed = urlparse(base)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ProviderError("نشانی سرویس TITAN معتبر نیست.")
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    is_local = parsed.hostname.lower() in local_hosts
    if runtime not in {"auto", "local", "cloud"}:
        raise ProviderError("AIMAX_TITAN_RUNTIME باید auto، local یا cloud باشد.")
    if runtime == "cloud" and not key:
        raise ProviderNotConfigured("کلید دسترسی برای سرویس ابری TITAN تنظیم نشده است.")
    if runtime == "auto" and not key and not is_local:
        raise ProviderNotConfigured("برای سرویس غیرمحلی، کلید دسترسی لازم است؛ یا AIMAX_TITAN_RUNTIME=local را فقط برای endpoint خصوصیِ مورداعتماد تنظیم کنید.")
    url = base if base.endswith("/chat/completions") else base + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    try:
        timeout = max(5, min(int(os.getenv("AIMAX_TITAN_TIMEOUT_SECONDS", "90")), 300))
        response = requests.post(
            url,
            headers=headers,
            json={"model": model, "messages": list(messages), "temperature": temperature},
            timeout=(10, timeout),
        )
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["message"]["content"]
        if isinstance(answer, list):
            answer = "".join(
                part.get("text", "") for part in answer if isinstance(part, dict)
            )
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Empty provider response")
        return answer.strip(), model
    except requests.RequestException as exc:
        raise ProviderError("اتصال به سرویس مدل TITAN ناموفق بود.") from exc
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ProviderError("پاسخ سرویس مدل TITAN معتبر نیست.") from exc
