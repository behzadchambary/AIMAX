import os
import re
import sqlite3
from pathlib import Path
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory, session
from werkzeug.security import generate_password_hash, check_password_hash
from aimax.router import answer

ROOT = Path(__file__).resolve().parent
DB_PATH = os.getenv("AIMAX_DB_PATH", str(ROOT / "aimax.db"))
app = Flask(__name__, static_folder="static")
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "CHANGE-THIS-SECRET-KEY-BEFORE-DEPLOYMENT"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "true").lower() == "true",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 14,
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,
)

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            phone TEXT,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")

def public_user(row):
    return {"id": row["id"], "username": row["username"], "email": row["email"]}

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "برای ادامه ابتدا وارد حساب AIMAX شوید یا ثبت‌نام کنید.", "auth_required": True}), 401
        return fn(*args, **kwargs)
    return wrapped

@app.get("/")
def home():
    return send_from_directory("static", "index.html")

@app.get("/api/health")
def health():
    from aimax.providers import configured_providers
    return jsonify({"ok": True, "app": "AIMAX", "configured_providers": configured_providers()})

@app.get("/api/me")
def me():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"user": None})
    with db() as conn:
        row = conn.execute("SELECT id, username, email FROM users WHERE id=?", (uid,)).fetchone()
    if not row:
        session.clear()
        return jsonify({"user": None})
    return jsonify({"user": public_user(row)})

@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", ""))
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
        return jsonify({"error": "نام کاربری باید ۳ تا ۳۲ نویسه و شامل حروف انگلیسی، عدد یا . _ - باشد."}), 400
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"error": "ایمیل معتبر وارد کنید."}), 400
    if len(password) < 8 or len(password) > 128:
        return jsonify({"error": "رمز عبور باید حداقل ۸ و حداکثر ۱۲۸ نویسه باشد."}), 400
    if phone and len(phone) > 30:
        return jsonify({"error": "شماره موبایل معتبر نیست."}), 400
    try:
        with db() as conn:
            cur = conn.execute(
                "INSERT INTO users(username,email,phone,password_hash) VALUES(?,?,?,?)",
                (username, email, phone or None, generate_password_hash(password))
            )
            uid = cur.lastrowid
            row = conn.execute("SELECT id, username, email FROM users WHERE id=?", (uid,)).fetchone()
        session.clear()
        session["user_id"] = uid
        session.permanent = True
        return jsonify({"ok": True, "user": public_user(row)}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "این نام کاربری یا ایمیل قبلاً ثبت شده است."}), 409

@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()
    if not row or not check_password_hash(row["password_hash"], password):
        return jsonify({"error": "ایمیل یا رمز عبور اشتباه است."}), 401
    session.clear()
    session["user_id"] = row["id"]
    session.permanent = True
    return jsonify({"ok": True, "user": public_user(row)})

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})

@app.post("/api/chat")
@login_required
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "پیام خالی است."}), 400
    if len(message) > 12000:
        return jsonify({"error": "پیام بیش از حد طولانی است."}), 413
    try:
        return jsonify(answer(message))
    except Exception:
        app.logger.exception("Chat request failed")
        return jsonify({"error": "خطای داخلی سرور. تنظیمات موتور هوش مصنوعی را بررسی کنید."}), 500

@app.post("/api/tools/run")
@login_required
def run_tool():
    data = request.get_json(silent=True) or {}
    tool = str(data.get("tool", ""))
    payload = data.get("payload") or {}
    allowed = {"game", "website", "app", "image", "video", "programming", "translation", "files", "voice", "music", "research"}
    if tool not in allowed or not isinstance(payload, dict):
        return jsonify({"error": "درخواست ابزار معتبر نیست."}), 400
    # Auth is enforced here. Actual generation engines are separate integrations
    # and are intentionally not faked as if they were connected.
    return jsonify({
        "ok": False,
        "service_connected": False,
        "message": "حساب شما تأیید شد؛ اما موتور ساخت این ابزار هنوز به AIMAX متصل نشده است."
    }), 503

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
else:
    init_db()
