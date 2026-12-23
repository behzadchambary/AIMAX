import json
import os
import urllib.error
import urllib.request

from flask import Blueprint, jsonify, request

ai_bp = Blueprint("ai", __name__)


def _config():
    key = os.getenv("AI_API_KEY", "").strip()
    base = os.getenv("AI_API_URL", "").strip().rstrip("/")
    model = os.getenv("AI_MODEL", "").strip()
    provider = os.getenv("AI_PROVIDER", "openai-compatible").strip().lower()
    timeout = max(10, min(int(os.getenv("AI_REQUEST_TIMEOUT", "90")), 180))
    if not key or not base or not model:
        raise RuntimeError("AI service configuration is incomplete. Check AI_API_KEY, AI_API_URL and AI_MODEL in Render.")
    # Accept either a complete chat-completions URL or an API base URL.
    endpoint = base if base.endswith("/chat/completions") else base + "/chat/completions"
    return key, endpoint, model, provider, timeout


def _completion(messages, temperature=0.7, max_tokens=1800):
    key, endpoint, model, provider, timeout = _config()
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Do not expose upstream response bodies; they may contain sensitive details.
        if exc.code in (401, 403):
            raise RuntimeError("AI provider rejected the API key or its permissions (401/403).") from None
        if exc.code == 404:
            raise RuntimeError("AI API endpoint was not found (404). Check AI_API_URL.") from None
        if exc.code == 429:
            raise RuntimeError("AI provider rate limit or credit limit reached (429).") from None
        raise RuntimeError(f"AI provider returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("Could not reach the AI provider. Check AI_API_URL and network access.") from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("AI provider returned an invalid response.") from None

    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("AI provider response did not contain a completion.")
    message = choices[0].get("message") or {}
    content = message.get("content", "")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("AI provider returned an empty response.")
    return content.strip(), provider


@ai_bp.post("/ai/chat")
def chat():
    body = request.get_json(silent=True) or {}
    messages = body.get("messages")
    if not isinstance(messages, list) or not messages or len(messages) > 30:
        return jsonify({"error": "Send between 1 and 30 chat messages."}), 400
    clean = []
    for item in messages:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            continue
        content = item.get("content")
        if isinstance(content, str) and content.strip():
            clean.append({"role": item["role"], "content": content[:12000]})
    if not clean or clean[-1]["role"] != "user":
        return jsonify({"error": "The last message must be from the user."}), 400
    try:
        answer, provider = _completion(
            [{"role": "system", "content": "You are AIMAX, a capable, helpful, accurate AI assistant. Respond in the same language as the user. Be clear about uncertainty."}] + clean
        )
        return jsonify({"reply": answer, "provider": provider})
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503


@ai_bp.post("/ai/generate")
def generate():
    body = request.get_json(silent=True) or {}
    tool = str(body.get("tool", "AIMAX tool"))[:120]
    prompt = str(body.get("prompt", "")).strip()[:12000]
    settings = body.get("settings") if isinstance(body.get("settings"), dict) else {}
    styles = body.get("styles") if isinstance(body.get("styles"), list) else []
    if not prompt:
        return jsonify({"error": "Describe what you want to create first."}), 400
    instruction = (
        f"You are the specialist assistant for {tool} inside AIMAX. "
        "Help the user produce a practical, detailed first result. "
        "Respect their chosen settings. If the requested output requires a separate media-generation "
        "engine or external build pipeline, provide a production-ready specification and state that "
        "the actual binary/media export requires that engine; never pretend a file was generated."
    )
    user_content = (
        f"Tool: {tool}\nSettings: {json.dumps(settings, ensure_ascii=False)[:5000]}\n"
        f"Selected styles: {json.dumps(styles, ensure_ascii=False)[:2000]}\n"
        f"User brief: {prompt}"
    )
    try:
        answer, provider = _completion([
            {"role": "system", "content": instruction},
            {"role": "user", "content": user_content},
        ], temperature=0.65, max_tokens=2400)
        return jsonify({"result": answer, "provider": provider, "output_type": "text"})
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503
