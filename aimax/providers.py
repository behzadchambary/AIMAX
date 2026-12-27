"""Capability-aware multi-provider routing for AIMAX TITAN.

Provider definitions are configured through AIMAX_TITAN_PROVIDERS_JSON. Secrets
are referenced by environment-variable name, never embedded in provider JSON.
Legacy AIMAX_TITAN_* and AIMAX_AI_* settings remain supported.
"""
from __future__ import annotations

import json
import os
import ipaddress
import logging
import re
import time
from urllib.parse import urlparse

import requests


class ProviderNotConfigured(RuntimeError):
    pass


class ProviderError(RuntimeError):
    pass


logger = logging.getLogger("aimax.titan.providers")


def _truthy(name):
    return os.getenv(name, "false").strip().lower() in {"1", "true", "yes", "on"}


def _safe_endpoint(value):
    try:
        parsed = urlparse(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname) and not parsed.username and not parsed.password and not parsed.query and not parsed.fragment
    except (TypeError, ValueError):
        return False




def _is_private_host(host):
    host = (host or "").strip().lower().strip("[]")
    if host in {"localhost", "localhost.localdomain", "::1"} or host.endswith(".internal") or "." not in host:
        return True
    try:
        return ipaddress.ip_address(host).is_private or ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _provider_definitions():
    raw = os.getenv("AIMAX_TITAN_PROVIDERS_JSON", "").strip()
    if raw:
        try:
            configured = json.loads(raw)
        except (TypeError, ValueError) as exc:
            raise ProviderNotConfigured("فهرست مدل‌های TITAN در تنظیمات سرور JSON معتبر نیست.") from exc
        if not isinstance(configured, list) or not configured or len(configured) > 12:
            raise ProviderNotConfigured("فهرست TITAN باید شامل ۱ تا ۱۲ ارائه‌دهنده باشد.")
        providers = []
        seen_ids = set()
        for index, item in enumerate(configured):
            if not isinstance(item, dict):
                continue
            provider_id = str(item.get("id", "provider-" + str(index + 1)))[:64]
            if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", provider_id) or provider_id in seen_ids:
                continue
            seen_ids.add(provider_id)
            base = str(item.get("base_url", "")).strip().rstrip("/")
            model = str(item.get("model", "")).strip()[:160]
            capabilities = item.get("capabilities", ["text"])
            if not _safe_endpoint(base) or not model or not isinstance(capabilities, list):
                continue
            key_env = str(item.get("api_key_env", "AIMAX_TITAN_API_KEY")).strip()
            key = os.getenv(key_env, "").strip() if key_env else ""
            runtime = str(item.get("runtime", os.getenv("AIMAX_TITAN_RUNTIME", "auto"))).lower()
            host = urlparse(base).hostname or ""
            local = _is_private_host(host)
            if runtime not in {"auto", "local", "cloud"}:
                continue
            if runtime == "cloud" and not key:
                continue
            if runtime == "local" and not local:
                continue
            if runtime == "auto" and not key and not local:
                continue
            try:
                priority = int(item.get("priority", index + 100))
                timeout = max(5, min(int(item.get("timeout_seconds", os.getenv("AIMAX_TITAN_TIMEOUT_SECONDS", "90"))), 300))
            except (TypeError, ValueError):
                continue
            providers.append({
                "id": provider_id, "base_url": base, "model": model, "key": key, "runtime": runtime,
                "priority": priority,
                "capabilities": {str(x).lower() for x in capabilities if isinstance(x, str)},
                "timeout": timeout,
            })
        return sorted(providers, key=lambda x: (x["priority"], x["id"]))

    base = (os.getenv("AIMAX_TITAN_BASE_URL", "").strip() or os.getenv("AIMAX_AI_BASE_URL", "").strip()).rstrip("/")
    model = os.getenv("AIMAX_TITAN_MODEL", "").strip() or os.getenv("AIMAX_AI_MODEL", "").strip()
    key = os.getenv("AIMAX_TITAN_API_KEY", "").strip() or os.getenv("AIMAX_AI_API_KEY", "").strip()
    runtime = os.getenv("AIMAX_TITAN_RUNTIME", "auto").strip().lower() or "auto"
    if not base or not model:
        return []
    if not _safe_endpoint(base):
        raise ProviderNotConfigured("نشانی سرویس TITAN معتبر نیست.")
    host = urlparse(base).hostname or ""
    local = _is_private_host(host)
    if runtime not in {"auto", "local", "cloud"}:
        raise ProviderNotConfigured("AIMAX_TITAN_RUNTIME باید auto، local یا cloud باشد.")
    if runtime == "cloud" and not key:
        return []
    if runtime == "local" and not local:
        return []
    if runtime == "auto" and not key and not local:
        return []
    capabilities = {"text"}
    if _truthy("AIMAX_TITAN_VISION_ENABLED"):
        capabilities.add("vision")
    return [{
        "id": "legacy-primary", "base_url": base, "model": model, "key": key, "runtime": runtime,
        "priority": 100, "capabilities": capabilities,
        "timeout": max(5, min(int(os.getenv("AIMAX_TITAN_TIMEOUT_SECONDS", "90")), 300)),
    }]


def provider_configured(required_capability="text"):
    try:
        return any(required_capability in item["capabilities"] for item in _provider_definitions())
    except (ProviderNotConfigured, TypeError, ValueError):
        return False


def provider_status():
    try:
        providers = _provider_definitions()
    except ProviderNotConfigured:
        providers = []
    return {
        "configured_count": len(providers),
        "providers": [{
            "id": item["id"], "model": item["model"], "priority": item["priority"],
            "runtime": "self_hosted" if item.get("runtime") == "local" or _is_private_host(urlparse(item["base_url"]).hostname) else "remote",
            "capabilities": sorted(item["capabilities"]),
            "credential_configured": bool(item["key"]),
        } for item in providers],
        "routing": "priority_with_failover",
    }


def _requires_vision(messages):
    for message in messages:
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, list) and any(isinstance(block, dict) and block.get("type") == "image_url" for block in content):
            return True
    return False


def chat_completion(messages, temperature=0.7, required_capability=None, provider_id=None):
    capability = required_capability or ("vision" if _requires_vision(messages) else "text")
    providers = [p for p in _provider_definitions() if capability in p["capabilities"]]
    if provider_id is not None:
        providers = [p for p in providers if p["id"] == provider_id]
        if not providers:
            raise ProviderNotConfigured("ارائه‌دهنده انتخاب‌شده وجود ندارد یا قابلیت موردنیاز را ندارد.")
    if not providers:
        if capability == "vision":
            raise ProviderNotConfigured("هیچ مدل بینایی سازگار در فهرست TITAN پیکربندی نشده است.")
        raise ProviderNotConfigured("موتور متنی TITAN پیکربندی نشده است. نشانی مدل و نام مدل را در تنظیمات سرور وارد کنید.")
    try:
        retries = max(1, min(int(os.getenv("AIMAX_TITAN_PROVIDER_RETRIES", "2")), 3))
        max_tokens = max(64, min(int(os.getenv("AIMAX_TITAN_MAX_OUTPUT_TOKENS", "4096")), 32768))
    except ValueError as exc:
        raise ProviderError("تنظیمات محدودیت درخواست TITAN معتبر نیست.") from exc

    last_error = None
    for provider in providers:
        url = provider["base_url"] if provider["base_url"].endswith("/chat/completions") else provider["base_url"] + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if provider["key"]:
            headers["Authorization"] = "Bearer " + provider["key"]
        for attempt in range(retries):
            started = time.perf_counter()
            try:
                response = requests.post(
                    url, headers=headers,
                    json={"model": provider["model"], "messages": list(messages),
                          "temperature": temperature, "max_tokens": max_tokens},
                    timeout=(10, provider["timeout"]),
                )
                response.raise_for_status()
                data = response.json()
                answer = data["choices"][0]["message"]["content"]
                if isinstance(answer, list):
                    answer = "".join(part.get("text", "") for part in answer if isinstance(part, dict))
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError("Empty provider response")
                logger.info("TITAN provider succeeded", extra={"provider_id": provider["id"], "model": provider["model"], "capability": capability, "latency_ms": round((time.perf_counter()-started)*1000, 2), "attempt": attempt+1})
                return answer.strip(), provider["model"]
            except requests.RequestException as exc:
                last_error = exc
                status = getattr(getattr(exc, "response", None), "status_code", None)
                logger.warning("TITAN provider failed", extra={"provider_id": provider["id"], "capability": capability, "status_code": status, "latency_ms": round((time.perf_counter()-started)*1000, 2), "attempt": attempt+1})
                if status is not None and status != 429 and status < 500:
                    break
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                last_error = exc
                logger.warning("TITAN provider returned an invalid response", extra={"provider_id": provider["id"], "capability": capability, "latency_ms": round((time.perf_counter()-started)*1000, 2), "attempt": attempt+1})
                break
    raise ProviderError("تمام ارائه‌دهندگان سازگار TITAN ناموفق بودند؛ مسیر جایگزین نیز بررسی شد.") from last_error
