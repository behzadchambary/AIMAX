import os
import time
from collections import defaultdict, deque

import requests
from flask import Blueprint, jsonify, request

core_bp = Blueprint("core", __name__)

# Lightweight per-process protection until account-based quotas are implemented.
_REQUESTS = defaultdict(deque)
WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 12
MAX_MESSAGE_CHARS = 12000


@core_bp.get("/health")
def health():
    configured = bool(os.getenv("AI_API_KEY") and os.getenv("AI_API_URL") and os.getenv("AI_MODEL"))
    return jsonify({
        "status": "ok",
        "service": "aimax-api",
        "version": "v1",
        "ai_configured": configured,
    }), 200


@core_bp.post("/ai/chat")
def ai_chat():
    # The provider key stays on the server and is never returned to the browser.
    api_key = os.getenv("AI_API_KEY")
    api_url = os.getenv("AI_API_URL")
    model = os.getenv("AI_MODEL")
    if not (api_key and api_url and model):
        return jsonify({"error": "AI provider is not configured on the server."}), 503

    now = time.time()
    client = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    bucket = _REQUESTS[client]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS_PER_WINDOW:
        return jsonify({"error": "Rate limit reached. Please wait a minute and try again."}), 429
    bucket.append(now)

    data = request.get_json(silent=True) or {}
    messages = data.get("messages")
    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "A non-empty messages array is required."}), 400

    safe_messages = []
    total_chars = 0
    for item in messages[-24:]:
        if not isinstance(item, dict) or item.get("role") not in ("system", "user", "assistant"):
            continue
        content = item.get("content")
        if not isinstance(content, str) or not content.strip():
            continue
        total_chars += len(content)
        safe_messages.append({"role": item["role"], "content": content[:MAX_MESSAGE_CHARS]})
    if not safe_messages or total_chars > MAX_MESSAGE_CHARS:
        return jsonify({"error": "Message is empty or too long (maximum 12,000 characters)."}), 400

    payload = {
        "model": model,
        "messages": safe_messages,
        "temperature": 0.7,
    }
    try:
        response = requests.post(
            api_url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=int(os.getenv("AI_REQUEST_TIMEOUT", "60")),
        )
        response.raise_for_status()
        result = response.json()
        answer = result.get("choices", [{}])[0].get("message", {}).get("content")
        if isinstance(answer, list):
            answer = "".join(part.get("text", "") for part in answer if isinstance(part, dict))
        if not isinstance(answer, str) or not answer.strip():
            return jsonify({"error": "The AI provider returned an empty response."}), 502
        return jsonify({"reply": answer, "model": model, "provider": os.getenv("AI_PROVIDER", "configured")}), 200
    except requests.Timeout:
        return jsonify({"error": "The AI provider timed out. Please try again."}), 504
    except requests.RequestException:
        return jsonify({"error": "Could not reach the AI provider. Check the server provider settings."}), 502
    except (ValueError, KeyError, TypeError, IndexError):
        return jsonify({"error": "The AI provider returned an unsupported response format."}), 502
