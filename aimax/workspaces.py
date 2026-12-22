"""Provider-backed execution endpoint for AIMAX workspaces."""
from flask import Blueprint, jsonify, request, session, current_app
from .models import User
from .assistants.service import AssistantError
from .assistants.service import ask_specialist

workspace_bp = Blueprint("workspaces", __name__, url_prefix="/api/tools")

@workspace_bp.post("/<tool_code>/run")
def run_tool(tool_code):
    from .assistants.catalog import ASSISTANTS
    if tool_code not in ASSISTANTS:
        return jsonify(ok=False, error="Unknown AIMAX tool."), 404
    if not session.get("user_id"):
        return jsonify(ok=False, error="Please sign in before creating."), 401
    data = request.get_json(silent=True) or {}
    description = data.get("description")
    if not isinstance(description, str) or not description.strip():
        return jsonify(ok=False, error="Describe what you want to create."), 400
    if len(description) > 12000:
        return jsonify(ok=False, error="Description is too long."), 413
    styles = data.get("styles", [])
    if not isinstance(styles, list): styles = []
    context = {"selected_styles": ", ".join(str(x)[:80] for x in styles[:20]),
               "project_goal": description[:1500], "dimension": str(data.get("dimension", "auto"))[:30],
               "quality": str(data.get("quality", "high"))[:30], "engine": str(data.get("engine", ""))[:50], "platform": str(data.get("platform", ""))[:50], "camera": str(data.get("camera", ""))[:50], "player_mode": str(data.get("player_mode", ""))[:50],\n               "tool_settings": data.get("tool_settings", {}) if isinstance(data.get("tool_settings", {}), dict) else {}}
    prompt = ("Prepare a detailed, actionable production specification for this AIMAX workspace. "
              "Do not claim that files or media have been generated. Return steps, deliverables, "
              "technical requirements and any missing inputs.\n\n" + description)
    try:
        answer = ask_specialist(tool_code, prompt, context)
        return jsonify(ok=True, message=answer, generated=False,
                       note="This is an AI production plan. Actual media/file generation requires a connected modality provider.")
    except AssistantError as exc:
        return jsonify(ok=False, error=str(exc), generated=False), exc.status_code
