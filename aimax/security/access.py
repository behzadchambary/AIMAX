from functools import wraps
from flask import jsonify
from flask_login import login_required,current_user
def roles_required(*roles):
    def deco(fn):
        @wraps(fn)
        @login_required
        def wrapped(*a,**kw):
            if current_user.role not in roles:return jsonify({"ok":False,"error":"forbidden"}),403
            return fn(*a,**kw)
        return wrapped
    return deco
