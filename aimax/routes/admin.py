from functools import wraps
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from ..extensions import db
from ..models import User, AuditLog
bp = Blueprint("admin", __name__)
def owner_only(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "owner":
            return jsonify({"ok":False,"error":"owner_access_required"}), 403
        return fn(*args, **kwargs)
    return wrapped
@bp.get("/overview")
@owner_only
def overview():
    return jsonify({"ok":True,"users":User.query.count()})
@bp.get("/sections")
@owner_only
def sections():
    from ..admin.registry import ADMIN_SECTIONS
    return jsonify({"ok":True,"sections":ADMIN_SECTIONS})
@bp.post("/audit")
@owner_only
def audit():
    data=request.get_json(silent=True) or {}
    row=AuditLog(actor_id=current_user.id, action=str(data.get("action","admin.event"))[:120],
                 details=data.get("details") if isinstance(data.get("details"),dict) else {})
    db.session.add(row); db.session.commit()
    return jsonify({"ok":True,"id":row.id}),201
