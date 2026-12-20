from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from ..extensions import db
from ..models import User
bp = Blueprint("auth", __name__)
@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    email, password = str(data.get("email","")).strip().lower(), str(data.get("password",""))
    if "@" not in email or len(password) < 12:
        return jsonify({"ok":False,"error":"valid_email_and_12_char_password_required"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"ok":False,"error":"email_already_registered"}), 409
    user = User(email=email); user.set_password(password)
    db.session.add(user); db.session.commit(); login_user(user)
    return jsonify({"ok":True,"user":{"id":user.id,"email":user.email,"role":user.role}}), 201
@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=str(data.get("email","")).strip().lower()).first()
    if not user or not user.is_active or not user.check_password(str(data.get("password",""))):
        return jsonify({"ok":False,"error":"invalid_credentials"}), 401
    login_user(user)
    return jsonify({"ok":True,"user":{"id":user.id,"email":user.email,"role":user.role}})
@bp.post("/logout")
@login_required
def logout():
    logout_user(); return jsonify({"ok":True})
@bp.get("/me")
@login_required
def me():
    return jsonify({"ok":True,"user":{"id":current_user.id,"email":current_user.email,"role":current_user.role}})
