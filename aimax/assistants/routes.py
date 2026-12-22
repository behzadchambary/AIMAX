"""Authenticated API routes for specialist assistants."""
from flask import Blueprint, current_app, jsonify, request, session
import re
import time
from .catalog import ASSISTANTS
from .service import AssistantError, ask_specialist

assistants_bp = Blueprint("assistants", __name__, url_prefix="/api/tools")


@assistants_bp.get("/assistants")
def assistant_catalog():
    return jsonify({"ok": True, "assistants": [{"tool": code, "name": item[0], "expertise": item[1]} for code, item in ASSISTANTS.items()]})


@assistants_bp.get("/chat/mood")
def chat_mood():
    if not (session.get("_user_id") or session.get("user_id")):
        return jsonify({"ok": False, "error": "Please sign in."}), 401
    until = float(session.get("chat_mood_until", 0) or 0)
    remaining = max(0, int(until - time.time() + 0.999))
    if remaining == 0 and session.pop("chat_mood_until", None) is not None:
        session["chat_mood_reconcile"] = True
    reconciled = session.pop("chat_mood_reconcile", False) if remaining == 0 else False
    return jsonify({"ok": True, "sulking": remaining > 0, "remaining": remaining,
                    "message": "من با تو به مدت ۵ دقیقه قهر هستم 😤" if remaining > 0 else
                    ("بیا آشتی! 😄❤️" if reconciled else "")})


@assistants_bp.post("/<tool_code>/assistant")
def specialist_assistant(tool_code):
    if tool_code not in ASSISTANTS:
        return jsonify({"ok": False, "error": "Unknown AIMAX tool."}), 404
    # Flask-Login stores _user_id; the explicit key also supports a future auth adapter.
    if not (session.get("_user_id") or session.get("user_id")):
        return jsonify({"ok": False, "error": "Please sign in to use specialist assistants."}), 401
    data = request.get_json(silent=True) or {}
    message = data.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"ok": False, "error": "Enter a message for your specialist assistant."}), 400
    if len(message) > 12000:
        return jsonify({"ok": False, "error": "Your message is too long. Maximum length is 12,000 characters."}), 413
    if tool_code == "chat":
        now = time.time()
        until = float(session.get("chat_mood_until", 0) or 0)
        if until > now:
            return jsonify({"ok": True, "sulking": True, "remaining": int(until - now + 0.999),
                            "message": "من با تو به مدت ۵ دقیقه قهر هستم 😤"}), 200
        rude_terms = [r"\b(?:fuck|shit|bitch|asshole|motherfucker)\b",
                      r"(?:کسکش|کصکش|کیر|کون|جنده|حرومزاده|بی‌شرف|بی‌ناموس|گوه|عن)"]
        if any(re.search(pattern, message.strip(), re.IGNORECASE) for pattern in rude_terms):
            session["chat_mood_until"] = now + 300
            session["chat_mood_reconcile"] = False
            return jsonify({"ok": True, "sulking": True, "remaining": 300,
                            "message": "اِ! با من این‌طوری صحبت می‌کنی؟ من با تو به مدت ۵ دقیقه قهر هستم 😤"}), 200
    try:
        context = data.get("context") if isinstance(data.get("context"), dict) else {}
        if tool_code == "chat":
            history = session.get("aimax_chat_history", [])
            if not isinstance(history, list): history = []
            context = dict(context)
            context["history"] = history[-12:]
        answer = ask_specialist(tool_code, message.strip(), context)
        if tool_code == "chat":
            history = session.get("aimax_chat_history", [])
            if not isinstance(history, list): history = []
            history = history[-10:] + [{"role": "user", "content": message.strip()[:4000]},
                                       {"role": "assistant", "content": answer[:4000]}]
            session["aimax_chat_history"] = history
        return jsonify({"ok": True, "tool": tool_code, "message": answer, "provider": current_app.config.get("AI_PROVIDER") or "configured-compatible-provider"})
    except AssistantError as exc:
        return jsonify({"ok": False, "error": str(exc)}), exc.status_code
