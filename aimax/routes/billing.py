from flask import Blueprint, jsonify
from flask_login import login_required
bp=Blueprint("billing",__name__)
@bp.get("/plans")
def plans():
    return jsonify({"ok":True,"plans":[{"code":"free"},{"code":"pro"},{"code":"premium"}]})
@bp.post("/checkout")
@login_required
def checkout():
    return jsonify({"ok":False,"error":"payment_gateway_not_configured"}),503
