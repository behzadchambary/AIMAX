from flask import Blueprint, jsonify
from flask_login import login_required
from ..tools.registry import TOOL_REGISTRY
bp = Blueprint("tools", __name__)
@bp.get("/")
def list_tools():
    return jsonify({"ok":True,"tools":TOOL_REGISTRY})
@bp.post("/<code>/run")
@login_required
def run_tool(code):
    if code not in TOOL_REGISTRY:
        return jsonify({"ok":False,"error":"unknown_tool"}),404
    return jsonify({"ok":False,"error":"provider_not_configured",
                    "message":"Connect a real provider before running this tool."}),503


@bp.post("/<code>/assistant")
@login_required
def tool_assistant(code):
    """Dedicated assistant endpoint; returns an honest unavailable status until a provider is wired."""
    from flask import request
    if code not in TOOL_REGISTRY:
        return jsonify({"ok": False, "error": "unknown_tool"}), 404
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"ok": False, "error": "message_required"}), 400
    return jsonify({"ok": False, "error": "assistant_provider_not_configured",
                    "message": "The specialist assistant is not connected to a live AI provider yet."}), 503
