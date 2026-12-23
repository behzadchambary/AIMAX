"""Persistent user workspace data: projects and preferences."""
import json
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request, session
from .extensions import db

personal_bp = Blueprint("personal", __name__, url_prefix="/api")


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    tool_code = db.Column(db.String(64), nullable=False, default="general")
    description = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class UserPreference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True, index=True)
    data = db.Column(db.Text, nullable=False, default="{}")
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


def signed_user_id():
    uid = session.get("user_id")
    return uid if uid else None


@personal_bp.get("/projects")
def list_projects():
    uid = signed_user_id()
    if not uid: return jsonify(ok=False, error="Please sign in."), 401
    rows = Project.query.filter_by(user_id=uid).order_by(Project.updated_at.desc()).all()
    return jsonify(ok=True, projects=[{"id": p.id, "title": p.title, "tool": p.tool_code,
        "description": p.description, "updated_at": p.updated_at.isoformat()} for p in rows])


@personal_bp.post("/projects")
def save_project():
    uid = signed_user_id()
    if not uid: return jsonify(ok=False, error="Please sign in."), 401
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()[:160]
    description = data.get("description", "")
    if not title or not isinstance(description, str) or len(description) > 12000:
        return jsonify(ok=False, error="A title and valid description are required."), 400
    project = Project(user_id=uid, title=title, tool_code=str(data.get("tool", "general"))[:64], description=description)
    db.session.add(project); db.session.commit()
    return jsonify(ok=True, project={"id": project.id, "title": project.title}), 201


@personal_bp.get("/settings")
def get_settings():
    uid = signed_user_id()
    if not uid: return jsonify(ok=False, error="Please sign in."), 401
    row = UserPreference.query.filter_by(user_id=uid).first()
    try: data = json.loads(row.data) if row else {}
    except (ValueError, TypeError): data = {}
    return jsonify(ok=True, settings=data)


@personal_bp.put("/settings")
def put_settings():
    uid = signed_user_id()
    if not uid: return jsonify(ok=False, error="Please sign in."), 401
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or len(json.dumps(data, ensure_ascii=False)) > 8000:
        return jsonify(ok=False, error="Invalid settings payload."), 400
    row = UserPreference.query.filter_by(user_id=uid).first()
    if row is None: row = UserPreference(user_id=uid); db.session.add(row)
    row.data = json.dumps(data, ensure_ascii=False)
    db.session.commit()
    return jsonify(ok=True, settings=data)


@personal_bp.get("/transactions")
def list_transactions():
    uid = signed_user_id()
    if not uid: return jsonify(ok=False, error="Please sign in."), 401
    # No financial records are fabricated. This list becomes populated by verified billing integrations.
    return jsonify(ok=True, transactions=[], note="No verified transactions are recorded for this account yet.")
