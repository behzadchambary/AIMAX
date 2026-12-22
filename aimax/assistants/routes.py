"""Authenticated API routes for specialist assistants."""
from flask import Blueprint, current_app, jsonify, request, session
from .catalog import ASSISTANTS
from .service import AssistantError, ask_specialist

assistants_bp = Blueprint("assistants", __name__, url_prefix="/api/tools")


@assistants_bp.get("/assistants")
def assistant_catalog():
    return jsonify({"ok": True, "assistants": [{"tool": code, "name": item[0], "expertise": item[1]} for code, item in ASSISTANTS.items()]})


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
    try:
        answer = ask_specialist(tool_code, message.strip(), data.get("context"))
        return jsonify({"ok": True, "tool": tool_code, "message": answer, "provider": current_app.config.get("AI_PROVIDER") or "configured-compatible-provider"})
    except AssistantError as exc:
        return jsonify({"ok": False, "error": str(exc)}), exc.status_code
