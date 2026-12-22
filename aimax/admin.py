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
