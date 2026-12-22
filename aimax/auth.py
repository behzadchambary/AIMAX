"""Session-based registration and authentication endpoints."""
import os, re
from flask import Blueprint, jsonify, request, session, current_app
from .extensions import db
from .models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None

@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")
    name = str(data.get("name", "")).strip()[:80]
    if not EMAIL_RE.match(email) or len(email) > 254:
        return jsonify(ok=False, error="Enter a valid email address."), 400
    if not isinstance(password, str) or len(password) < 10 or len(password) > 128:
        return jsonify(ok=False, error="Password must be 10–128 characters."), 400
    if User.query.filter_by(email=email).first():
        return jsonify(ok=False, error="An account with this email already exists."), 409
    user = User(email=email, display_name=name)
    user.set_password(password)
    # Public registration must never grant administrative privileges.
    # The owner role is assigned only by the server-side bootstrap process.
    db.session.add(user); db.session.commit()
    session.clear(); session["user_id"] = user.id
    return jsonify(ok=True, user={"id": user.id, "email": user.email, "name": user.display_name, "role": user.role}), 201

@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")
    user = User.query.filter_by(email=email).first()
    if not user or not user.is_active or not user.check_password(password if isinstance(password, str) else ""):
        return jsonify(ok=False, error="Email or password is incorrect."), 401
    session.clear(); session["user_id"] = user.id
    return jsonify(ok=True, user={"id": user.id, "email": user.email, "name": user.display_name, "role": user.role})

@auth_bp.get("/me")
def me():
    user = current_user()
    if not user: return jsonify(ok=False, error="Not signed in."), 401
    return jsonify(ok=True, user={"id": user.id, "email": user.email, "name": user.display_name, "role": user.role})

@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)
