from flask import Blueprint, jsonify
from sqlalchemy import text
from ..extensions import db
bp = Blueprint("health", __name__)
@bp.get("/api/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"ok": True, "service": "AIMAX", "database": "ok"})
    except Exception:
        db.session.rollback()
        return jsonify({"ok": False, "service": "AIMAX", "database": "unavailable"}), 503
