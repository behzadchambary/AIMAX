"""Read-only administrative APIs for AIMAX."""
from flask import Blueprint, jsonify, request, session
from sqlalchemy import func, or_
from .extensions import db
from .models import User

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def require_admin():
    uid = session.get("user_id")
    user = db.session.get(User, uid) if uid else None
    if not user or not user.is_active or user.role not in ("owner", "admin"):
        return None
    return user


@admin_bp.get("/overview")
def overview():
    user = require_admin()
    if not user:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    total = db.session.query(func.count(User.id)).scalar() or 0
    active = db.session.query(func.count(User.id)).filter(User.is_active.is_(True)).scalar() or 0
    admins = db.session.query(func.count(User.id)).filter(User.role.in_(("owner", "admin"))).scalar() or 0
    recent = User.query.order_by(User.created_at.desc()).limit(8).all()
    return jsonify(ok=True, stats={"users_total": total, "users_active": active, "administrators": admins},
                   recent_users=[{"id": x.id, "name": x.display_name, "email": x.email,
                                  "role": x.role, "active": x.is_active,
                                  "created_at": x.created_at.isoformat()} for x in recent])


@admin_bp.get("/users")
def users():
    user = require_admin()
    if not user:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    query = User.query
    search = str(request.args.get("q", "")).strip()[:120]
    if search:
        pattern = "%" + search.replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.filter(or_(User.email.ilike(pattern), User.display_name.ilike(pattern)))
    total = query.count()
    page = max(1, min(int(request.args.get("page", 1) or 1), 100000))
    rows = query.order_by(User.created_at.desc()).offset((page - 1) * 25).limit(25).all()
    return jsonify(ok=True, total=total, page=page,
                   users=[{"id": x.id, "name": x.display_name, "email": x.email,
                           "role": x.role, "active": x.is_active,
                           "created_at": x.created_at.isoformat()} for x in rows])


@admin_bp.post("/users/<int:user_id>/status")
def update_user_status(user_id):
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    target = db.session.get(User, user_id)
    if not target:
        return jsonify(ok=False, error="User not found."), 404
    if target.role == "owner" or target.id == actor.id:
        return jsonify(ok=False, error="You cannot suspend an owner or your own account."), 403
    if actor.role != "owner" and target.role == "admin":
        return jsonify(ok=False, error="Only the owner can manage administrator accounts."), 403
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("active"), bool):
        return jsonify(ok=False, error="A boolean active value is required."), 400
    target.is_active = data["active"]
    db.session.commit()
    return jsonify(ok=True, user={"id": target.id, "active": target.is_active})


@admin_bp.delete("/users/<int:user_id>")
def delete_user(user_id):
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    target = db.session.get(User, user_id)
    if not target:
        return jsonify(ok=False, error="User not found."), 404
    if target.role == "owner" or target.id == actor.id:
        return jsonify(ok=False, error="You cannot delete an owner or your own account."), 403
    if actor.role != "owner" and target.role == "admin":
        return jsonify(ok=False, error="Only the owner can delete administrator accounts."), 403
    if target.role == "admin" and actor.role != "owner":
        return jsonify(ok=False, error="Only the owner can delete administrator accounts."), 403
    db.session.delete(target)
    db.session.commit()
    return jsonify(ok=True, deleted_user_id=user_id)
