import os
import re
import sqlite3
from pathlib import Path
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory, session
from werkzeug.utils import secure_filename
import uuid
from werkzeug.security import generate_password_hash, check_password_hash
from aimax.router import answer

ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = Path(os.getenv("AIMAX_UPLOAD_DIR", str(ROOT / "uploads")))
ALLOWED_EXTENSIONS = {"png","jpg","jpeg","gif","webp","mp4","webm","mov","mp3","wav","ogg","m4a","pdf","txt","md","csv","json","docx","zip"}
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
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "is_active" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")
        if "plan" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN plan TEXT NOT NULL DEFAULT 'free'")
        conn.execute("""CREATE TABLE IF NOT EXISTS usage_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            kind TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS plans (
            code TEXT PRIMARY KEY, title TEXT NOT NULL, price REAL NOT NULL DEFAULT 0,
            duration_days INTEGER NOT NULL DEFAULT 30, daily_limit INTEGER NOT NULL DEFAULT 20,
            is_active INTEGER NOT NULL DEFAULT 1)""")
        conn.execute("""INSERT OR IGNORE INTO plans(code,title,price,duration_days,daily_limit) VALUES
            ('free','Free',0,0,20),('premium','Premium',0,30,200),('pro','Pro',0,30,1000)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS subscriptions (
            user_id INTEGER PRIMARY KEY, plan_code TEXT NOT NULL, starts_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT, FOREIGN KEY(user_id) REFERENCES users(id))""")
        # Admin finance ledger. Only verified gateway payments may become income.
        conn.execute("""CREATE TABLE IF NOT EXISTS finance_settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '')""")
        conn.execute("""CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, plan_code TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0), currency TEXT NOT NULL DEFAULT 'IRR',
            status TEXT NOT NULL DEFAULT 'pending', gateway TEXT NOT NULL DEFAULT 'not_configured',
            gateway_ref TEXT UNIQUE, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            verified_at TEXT, FOREIGN KEY(user_id) REFERENCES users(id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS admin_withdrawals (
            id INTEGER PRIMARY KEY AUTOINCREMENT, amount REAL NOT NULL CHECK(amount > 0),
            status TEXT NOT NULL DEFAULT 'requested', note TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, processed_at TEXT)""")
        conn.execute("INSERT OR IGNORE INTO finance_settings(key,value) VALUES('bank_card',''),('bank_iban',''),('bank_holder','')")
        conn.execute("""CREATE TABLE IF NOT EXISTS themes (code TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT DEFAULT '', primary_color TEXT DEFAULT '#168cff', accent_color TEXT DEFAULT '#00d4ff', background TEXT DEFAULT '#050a12', is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("INSERT OR IGNORE INTO themes(code,title,description) VALUES('neon-blue','مشکی و آبی نئونی','قالب پیش‌فرض AIMAX')")
        # Optional first-run admin bootstrap; credentials are supplied only in hosting environment.
        admin_name=os.getenv('AIMAX_ADMIN_USERNAME','').strip()
        admin_pass=os.getenv('AIMAX_ADMIN_PASSWORD','')
        if admin_name and admin_pass and len(admin_pass)>=12:
            admin_email=os.getenv('AIMAX_ADMIN_EMAIL', f'{admin_name}@aimax.local').strip().lower()
            exists=conn.execute('SELECT id FROM users WHERE username=? COLLATE NOCASE',(admin_name,)).fetchone()
            if not exists:
                conn.execute('INSERT INTO users(username,email,password_hash) VALUES(?,?,?)',
                    (admin_name,admin_email,generate_password_hash(admin_pass)))

def is_admin_email(email):
    configured = os.getenv("AIMAX_ADMIN_EMAIL", "").strip().lower()
    if configured and email.strip().lower() == configured:
        return True
    configured_name = os.getenv("AIMAX_ADMIN_USERNAME", "").strip().lower()
    return bool(configured_name) and email.strip().lower() == f"{configured_name}@aimax.local"

def public_user(row):
    return {"id": row["id"], "username": row["username"], "email": row["email"],
            "is_admin": is_admin_email(row["email"]),
            "is_active": bool(row["is_active"]) if "is_active" in row.keys() else True}

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        uid = session.get("user_id")
        if not uid:
            return jsonify({"error": "ابتدا وارد حساب شوید."}), 401
        with db() as conn:
            row = conn.execute("SELECT email FROM users WHERE id=?", (uid,)).fetchone()
        if not row or not is_admin_email(row["email"]):
            return jsonify({"error": "دسترسی مدیر اصلی لازم است."}), 403
        return fn(*args, **kwargs)
    return wrapped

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
    identity = str(data.get("email", data.get("username", ""))).strip().lower()
    password = str(data.get("password", ""))
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE OR username=? COLLATE NOCASE", (identity, identity)).fetchone()
    if not row or not check_password_hash(row["password_hash"], password):
        return jsonify({"error": "ایمیل یا رمز عبور اشتباه است."}), 401
    if not row["is_active"]:
        return jsonify({"error": "این حساب غیرفعال شده است. با مدیر برنامه تماس بگیرید."}), 403
    session.clear()
    session["user_id"] = row["id"]
    session.permanent = True
    return jsonify({"ok": True, "user": public_user(row)})

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})

def usage_today(conn, uid):
    return conn.execute("SELECT COUNT(*) FROM usage_events WHERE user_id=? AND date(created_at)=date('now')", (uid,)).fetchone()[0]

def check_and_record_usage(uid, kind):
    with db() as conn:
        user=conn.execute("SELECT plan FROM users WHERE id=?",(uid,)).fetchone()
        plan=conn.execute("SELECT daily_limit FROM plans WHERE code=? AND is_active=1",(user['plan'] if user else 'free',)).fetchone()
        limit=int(plan['daily_limit']) if plan else 20
        used=usage_today(conn,uid)
        if used >= limit:
            return False, used, limit
        conn.execute("INSERT INTO usage_events(user_id,kind) VALUES(?,?)",(uid,kind))
        return True, used+1, limit

@app.get("/api/admin/overview")
@admin_required
def admin_overview():
    with db() as conn:
        total=conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active=conn.execute("SELECT COUNT(*) FROM users WHERE is_active=1").fetchone()[0]
        users=conn.execute("""SELECT u.id,u.username,u.email,u.is_active,u.plan,u.created_at,
          (SELECT COUNT(*) FROM usage_events e WHERE e.user_id=u.id) AS total_usage,
          (SELECT COUNT(*) FROM usage_events e WHERE e.user_id=u.id AND date(e.created_at)=date('now')) AS today_usage,
          s.expires_at FROM users u LEFT JOIN subscriptions s ON s.user_id=u.id ORDER BY u.id DESC LIMIT 200""").fetchall()
        plans=conn.execute("SELECT * FROM plans ORDER BY price, duration_days").fetchall()
        themes=conn.execute("SELECT * FROM themes ORDER BY created_at DESC").fetchall()
    return jsonify({"stats":{"users":total,"active_users":active,"inactive_users":total-active},"users":[dict(x) for x in users],"plans":[dict(x) for x in plans],"themes":[dict(x) for x in themes]})

@app.post("/api/admin/plans")
@admin_required
def admin_save_plan():
    d=request.get_json(silent=True) or {}
    code=str(d.get('code','')).strip().lower(); title=str(d.get('title','')).strip()
    try: price=float(d.get('price',0)); days=int(d.get('duration_days',30)); limit=int(d.get('daily_limit',20))
    except (TypeError,ValueError): return jsonify({"error":"Invalid plan values"}),400
    if not re.fullmatch(r'[a-z0-9_-]{2,24}',code) or not title or price<0 or days<0 or limit<0 or limit>100000:
        return jsonify({"error":"Plan details are invalid"}),400
    with db() as conn:
        conn.execute("INSERT INTO plans(code,title,price,duration_days,daily_limit,is_active) VALUES(?,?,?,?,?,1) ON CONFLICT(code) DO UPDATE SET title=excluded.title,price=excluded.price,duration_days=excluded.duration_days,daily_limit=excluded.daily_limit,is_active=1",(code,title,price,days,limit))
    return jsonify({"ok":True})

@app.post("/api/admin/themes")
@admin_required
def admin_save_theme():
    d=request.get_json(silent=True) or {}
    code=str(d.get("code","")).strip().lower()
    title=str(d.get("title","")).strip()
    description=str(d.get("description","")).strip()[:300]
    primary=str(d.get("primary_color","#168cff"))
    accent=str(d.get("accent_color","#00d4ff"))
    background=str(d.get("background","#050a12"))
    if not re.fullmatch(r"[a-z0-9_-]{2,32}",code) or not title:
        return jsonify({"error":"کد و نام طرح معتبر نیست."}),400
    if not all(re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in (primary,accent,background)):
        return jsonify({"error":"رنگ‌ها باید کد HEX شش‌رقمی باشند."}),400
    with db() as conn:
        conn.execute("""INSERT INTO themes(code,title,description,primary_color,accent_color,background,is_active)
        VALUES(?,?,?,?,?,?,1) ON CONFLICT(code) DO UPDATE SET title=excluded.title,description=excluded.description,
        primary_color=excluded.primary_color,accent_color=excluded.accent_color,background=excluded.background,is_active=1""",
        (code,title,description,primary,accent,background))
    return jsonify({"ok":True})

@app.post("/api/admin/themes/<code>/toggle")
@admin_required
def admin_toggle_theme(code):
    with db() as conn:
        row=conn.execute("SELECT is_active FROM themes WHERE code=?",(code,)).fetchone()
        if not row: return jsonify({"error":"طرح پیدا نشد."}),404
        conn.execute("UPDATE themes SET is_active=? WHERE code=?",(0 if row["is_active"] else 1,code))
    return jsonify({"ok":True})

@app.post("/api/admin/plans/<code>/toggle")
@admin_required
def admin_toggle_plan(code):
    if code == "free": return jsonify({"error":"طرح رایگان پایه قابل غیرفعال‌سازی نیست."}),400
    with db() as conn:
        row=conn.execute("SELECT is_active FROM plans WHERE code=?",(code,)).fetchone()
        if not row: return jsonify({"error":"اشتراک پیدا نشد."}),404
        conn.execute("UPDATE plans SET is_active=? WHERE code=?",(0 if row["is_active"] else 1,code))
    return jsonify({"ok":True})

@app.post("/api/admin/users/<int:user_id>/plan")
@admin_required
def admin_assign_plan(user_id):
    d=request.get_json(silent=True) or {}; code=str(d.get('plan','free'))
    with db() as conn:
        plan=conn.execute("SELECT * FROM plans WHERE code=? AND is_active=1",(code,)).fetchone()
        user=conn.execute("SELECT id FROM users WHERE id=?",(user_id,)).fetchone()
        if not plan or not user: return jsonify({"error":"User or plan not found"}),404
        conn.execute("UPDATE users SET plan=? WHERE id=?",(code,user_id))
        if int(plan['duration_days'])>0:
            conn.execute("INSERT INTO subscriptions(user_id,plan_code,starts_at,expires_at) VALUES(?,?,CURRENT_TIMESTAMP,datetime('now',?)) ON CONFLICT(user_id) DO UPDATE SET plan_code=excluded.plan_code,starts_at=CURRENT_TIMESTAMP,expires_at=excluded.expires_at",(user_id,code,f"+{int(plan['duration_days'])} days"))
        else:
            conn.execute("DELETE FROM subscriptions WHERE user_id=?",(user_id,))
    return jsonify({"ok":True})

@app.post("/api/admin/users/<int:user_id>/toggle")
@admin_required
def admin_toggle_user(user_id):
    if user_id == session.get("user_id"):
        return jsonify({"error":"Cannot disable the owner account"}),400
    with db() as conn:
        row=conn.execute("SELECT id,is_active FROM users WHERE id=?",(user_id,)).fetchone()
        if not row: return jsonify({"error":"User not found"}),404
        status=0 if row['is_active'] else 1
        conn.execute("UPDATE users SET is_active=? WHERE id=?",(status,user_id))
    return jsonify({"ok":True,"is_active":bool(status)})

@app.get("/api/admin/finance")
@admin_required
def admin_finance():
    with db() as conn:
        settings={r['key']:r['value'] for r in conn.execute("SELECT key,value FROM finance_settings")}
        totals=conn.execute("SELECT COALESCE(SUM(amount),0) AS income, COUNT(*) AS count FROM payments WHERE status='verified'").fetchone()
        withdrawals=conn.execute("SELECT COALESCE(SUM(amount),0) FROM admin_withdrawals WHERE status='paid'").fetchone()[0]
        rows=conn.execute("SELECT p.*,u.username FROM payments p LEFT JOIN users u ON u.id=p.user_id ORDER BY p.id DESC LIMIT 100").fetchall()
        requests=conn.execute("SELECT * FROM admin_withdrawals ORDER BY id DESC LIMIT 100").fetchall()
    income=float(totals['income'] or 0)
    return jsonify({'settings':settings,'income':income,'withdrawn':float(withdrawals or 0),'available':income-float(withdrawals or 0),'payments':[dict(r) for r in rows],'withdrawals':[dict(r) for r in requests], 'gateway_configured':False})

@app.post("/api/admin/finance/bank")
@admin_required
def admin_save_bank():
    d=request.get_json(silent=True) or {}
    card=re.sub(r'\s+','',str(d.get('bank_card','')))
    iban=re.sub(r'\s+','',str(d.get('bank_iban',''))).upper()
    holder=str(d.get('bank_holder','')).strip()[:100]
    if card and not re.fullmatch(r'\d{16}',card): return jsonify({'error':'شماره کارت باید ۱۶ رقم باشد.'}),400
    if iban and not re.fullmatch(r'IR\d{24}',iban): return jsonify({'error':'شماره شبا باید با IR و ۲۴ رقم ادامه یابد.'}),400
    with db() as conn:
        for k,v in [('bank_card',card),('bank_iban',iban),('bank_holder',holder)]:
            conn.execute('INSERT INTO finance_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(k,v))
    return jsonify({'ok':True})

@app.post("/api/admin/finance/withdrawals")
@admin_required
def admin_request_withdrawal():
    d=request.get_json(silent=True) or {}
    try: amount=float(d.get('amount',0))
    except (TypeError,ValueError): return jsonify({'error':'مبلغ نامعتبر است.'}),400
    if amount<=0: return jsonify({'error':'مبلغ باید بیشتر از صفر باشد.'}),400
    with db() as conn:
        income=float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='verified'").fetchone()[0] or 0)
        paid=float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM admin_withdrawals WHERE status='paid'").fetchone()[0] or 0)
        pending=float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM admin_withdrawals WHERE status IN ('requested','approved')").fetchone()[0] or 0)
        if amount>income-paid-pending: return jsonify({'error':'موجودی قابل برداشت کافی نیست.'}),400
        conn.execute("INSERT INTO admin_withdrawals(amount,note) VALUES(?,?)",(amount,str(d.get('note',''))[:300]))
    return jsonify({'ok':True})

@app.post("/api/admin/finance/withdrawals/<int:wid>/status")
@admin_required
def admin_withdrawal_status(wid):
    d=request.get_json(silent=True) or {}; status=str(d.get('status',''))
    if status not in ('approved','paid','rejected'): return jsonify({'error':'وضعیت نامعتبر است.'}),400
    with db() as conn:
        row=conn.execute('SELECT * FROM admin_withdrawals WHERE id=?',(wid,)).fetchone()
        if not row: return jsonify({'error':'درخواست پیدا نشد.'}),404
        if row['status']=='paid' and status!='paid': return jsonify({'error':'برداشت پرداخت‌شده قابل تغییر نیست.'}),409
        if status=='paid':
            income=float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='verified'").fetchone()[0] or 0)
            paid=float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM admin_withdrawals WHERE status='paid' AND id<>?",(wid,)).fetchone()[0] or 0)
            pending=float(conn.execute("SELECT COALESCE(SUM(amount),0) FROM admin_withdrawals WHERE status IN ('requested','approved') AND id<>?",(wid,)).fetchone()[0] or 0)
            if float(row['amount'])>income-paid-pending: return jsonify({'error':'موجودی کافی نیست.'}),400
        conn.execute('UPDATE admin_withdrawals SET status=?,processed_at=CURRENT_TIMESTAMP WHERE id=?',(status,wid))
    return jsonify({'ok':True})

@app.post("/api/chat")
@login_required
def chat():
    # Accept regular JSON messages and multipart messages with attachments.
    if request.mimetype == "multipart/form-data":
        message = str(request.form.get("message", "")).strip()
        files = request.files.getlist("files")
    else:
        data = request.get_json(silent=True) or {}
        message = str(data.get("message", "")).strip()
        files = []
    if not message and not files:
        return jsonify({"error": "پیام یا فایلی برای ارسال انتخاب نشده است."}), 400
    if len(message) > 12000:
        return jsonify({"error": "پیام بیش از حد طولانی است."}), 413
    allowed, used, limit = check_and_record_usage(session["user_id"], "chat")
    if not allowed:
        return jsonify({"error": f"Daily usage limit reached ({used}/{limit})."}), 429
    saved, extracted = [], []
    if files:
        user_dir = UPLOAD_DIR / str(session["user_id"])
        user_dir.mkdir(parents=True, exist_ok=True)
        for item in files:
            if not item or not item.filename:
                continue
            original = secure_filename(item.filename)
            ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
            if ext not in ALLOWED_EXTENSIONS:
                return jsonify({"error": f"نوع فایل مجاز نیست: {original}"}), 400
            stored = f"{uuid.uuid4().hex}.{ext}"
            item.save(user_dir / stored)
            saved.append({"name": original, "type": item.mimetype or "application/octet-stream", "size": (user_dir / stored).stat().st_size})
            if ext in {"txt", "md", "csv", "json"}:
                try:
                    content = (user_dir / stored).read_text(encoding="utf-8", errors="replace")[:20000]
                    extracted.append(f"\n[متن فایل {original}]\n{content}")
                except OSError:
                    pass
    prompt = message or "لطفاً فایل پیوست‌شده را بررسی کن."
    if saved:
        prompt += "\nفایل‌های دریافت‌شده: " + ", ".join(x["name"] for x in saved)
    if extracted:
        prompt += "\n" + "\n".join(extracted)
    try:
        result = answer(prompt)
        result["attachments"] = saved
        if saved and not extracted:
            result["attachment_note"] = "فایل‌ها دریافت و ذخیره شدند؛ محتوای تصویری، صوتی، ویدیویی و اسناد غیرمتنی هنوز برای تحلیل مستقیم به موتور چندرسانه‌ای نیاز دارد."
        return jsonify(result)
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
    allowed, used, limit = check_and_record_usage(session["user_id"], tool)
    if not allowed:
        return jsonify({"error": f"Daily usage limit reached ({used}/{limit})."}), 429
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
