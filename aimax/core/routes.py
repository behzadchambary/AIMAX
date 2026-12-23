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

    tool_code = data.get("tool", "")
    specialist_profiles = {
        "Game Studio": ("Game Design Assistant", "game mechanics, genres, level design, characters, narrative, engines, performance and platform planning"),
        "Website Builder": ("Website Architect", "information architecture, responsive UX, accessibility, SEO and implementation"),
        "App Builder": ("Application Architect", "application flows, UI, data models, APIs, testing and release planning"),
        "Image Studio": ("Image Art Director", "composition, lighting, visual styles, image concepts and prompt refinement"),
        "Video Studio": ("Video Director", "scripts, storyboards, shot lists, camera language and post-production"),
        "Music & Voice": ("Audio Producer", "music direction, arrangement, sound design, voice and audio production"),
        "Code Assistant": ("Software Engineering Assistant", "architecture, debugging, tests, security and maintainable code"),
        "Translation": ("Localization Specialist", "translation, terminology, localization and linguistic quality"),
        "Data Analysis": ("Data Analyst", "data cleaning, statistical reasoning, visualization and interpretation"),
        "Web Search": ("Research Assistant", "research strategy, source evaluation, synthesis and evidence")
    }
    profile = specialist_profiles.get(tool_code)
    if profile:
        safe_messages.insert(0, {"role": "system", "content": (
            f"You are {profile[0]}, AIMAX's dedicated specialist. Your expertise: {profile[1]}. "
            "Give actionable, tool-specific help. Never claim that a file, image, video, audio, APK, "
            "payment or deployment was completed unless a connected service confirms it. Reply in the user's language."
        )})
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


@core_bp.post("/ai/generate")
def ai_generate():
    """Generate a tool-specific textual project result through the configured OpenAI-compatible provider."""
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
    tool = data.get("tool")
    prompt = data.get("prompt")
    settings = data.get("settings", {})
    styles = data.get("styles", [])
    if not isinstance(tool, str) or not isinstance(prompt, str) or not prompt.strip():
        return jsonify({"error": "A tool name and non-empty prompt are required."}), 400
    if len(prompt) > MAX_MESSAGE_CHARS:
        return jsonify({"error": "Prompt is too long (maximum 12,000 characters)."}), 400
    if not isinstance(settings, dict) or not isinstance(styles, list):
        return jsonify({"error": "Invalid tool settings or styles."}), 400

    system = (
        "You are AIMAX, a professional AI creation assistant. "
        "Help the user produce a useful, detailed first deliverable for the selected tool. "
        "Respect the selected settings and styles. Be clear about what is a plan, source code, "
        "or text deliverable; never claim that an APK, image, video, audio file, or other binary "
        "artifact has been rendered or exported unless it actually has. Respond in the user's language."
    )
    user_content = (
        f"Selected AIMAX tool: {tool[:160]}\\n"
        f"Selected settings: {str(settings)[:6000]}\\n"
        f"Selected styles: {str(styles[:40])[:2000]}\\n"
        f"User request: {prompt}"
    )
    try:
        response = requests.post(
            api_url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
                "temperature": 0.7,
            },
            timeout=int(os.getenv("AI_REQUEST_TIMEOUT", "60")),
        )
        response.raise_for_status()
        result = response.json()
        answer = result.get("choices", [{}])[0].get("message", {}).get("content")
        if isinstance(answer, list):
            answer = "".join(part.get("text", "") for part in answer if isinstance(part, dict))
        if not isinstance(answer, str) or not answer.strip():
            return jsonify({"error": "The AI provider returned an empty response."}), 502
        return jsonify({
            "result": answer,
            "model": model,
            "provider": os.getenv("AI_PROVIDER", "configured"),
        }), 200
    except requests.Timeout:
        return jsonify({"error": "The AI provider timed out. Please try again."}), 504
    except requests.RequestException:
        return jsonify({"error": "Could not reach the AI provider. Check the server provider settings."}), 502
    except (ValueError, KeyError, TypeError, IndexError):
        return jsonify({"error": "The AI provider returned an unsupported response format."}), 502
