"""Provider adapters. API keys stay on the server, never in browser JavaScript."""
import os
import requests

TIMEOUT = 45

def configured_providers():
    names = []
    if os.getenv("OPENAI_COMPAT_BASE_URL") and os.getenv("OPENAI_COMPAT_API_KEY"):
        names.append("openai_compatible")
    if os.getenv("GEMINI_API_KEY"):
        names.append("gemini")
    return names

def _openai_compatible(message):
    base = os.environ["OPENAI_COMPAT_BASE_URL"].rstrip("/")
    key = os.environ["OPENAI_COMPAT_API_KEY"]
    model = os.getenv("OPENAI_COMPAT_MODEL", "default")
    url = base if base.endswith("/chat/completions") else base + "/chat/completions"
    response = requests.post(
        url,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={"model": model, "messages": [{"role": "user", "content": message}]},
        timeout=TIMEOUT
    )
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]

def _gemini(message):
    key = os.environ["GEMINI_API_KEY"]
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    response = requests.post(
        url,
        params={"key": key},
        json={"contents": [{"parts": [{"text": message}]}]},
        timeout=TIMEOUT
    )
    response.raise_for_status()
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]

def call_provider(name, message):
    if name == "openai_compatible":
        return _openai_compatible(message)
    if name == "gemini":
        return _gemini(message)
    raise ValueError("Unknown provider")
