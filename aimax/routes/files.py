from flask import Blueprint, jsonify
from flask_login import login_required
bp=Blueprint("files",__name__)
@bp.get("/")
@login_required
def list_files():
    return jsonify({"ok":True,"files":[],"storage":"not_configured"})
@bp.post("/upload")
@login_required
def upload():
    return jsonify({"ok":False,"error":"object_storage_not_configured"}),503
