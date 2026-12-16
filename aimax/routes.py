from flask import Blueprint, jsonify, request
from .providers import provider_status

api_bp = Blueprint("api", __name__)

@api_bp.get("/status")
def status():
    return jsonify({"app": "AIMAX", "ai": provider_status()})

@api_bp.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("message", "")).strip()
    if not prompt:
        return jsonify({"error": "پیام خالی است."}), 400
    # Deliberately no fake AI response: connect a provider in aimax/providers.py.
    return jsonify({
        "error": "سرویس هوش مصنوعی هنوز پیکربندی نشده است.",
        "accepted": False
    }), 503
