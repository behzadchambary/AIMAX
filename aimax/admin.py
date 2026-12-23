"""Private AIMAX administration API. Access is granted only by server-side credentials."""
import hmac, os, json, socket, ipaddress, urllib.request, urllib.error
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify, request, session, render_template, redirect, url_for
from sqlalchemy import func
from aimax.extensions import db, csrf

admin_bp = Blueprint("admin", __name__)
class AdminConfig(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), unique=True, nullable=False)
    value = db.Column(db.JSON, nullable=False, default=dict)
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
class AdminAudit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(120), nullable=False)
    actor = db.Column(db.String(254), nullable=False)
    detail = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

def _get(key, default=None):
    row = AdminConfig.query.filter_by(key=key).first()
    return row.value if row else default
def _set(key, value):
    row = AdminConfig.query.filter_by(key=key).first()
    if row is None:
        row = AdminConfig(key=key, value=value); db.session.add(row)
    else: row.value = value
    db.session.commit()
    actor = session.get("aimax_admin_email", "unknown")
    db.session.add(AdminAudit(action="settings.update."+key, actor=actor, detail={"key": key}))
    db.session.commit()
def _authorized():
    return bool(session.get("aimax_admin_authenticated") is True and session.get("aimax_admin_email"))
def _deny():
    return jsonify(ok=False, error="Administrator access required."), 401
def _json():
    return request.get_json(silent=True) or {}

@admin_bp.get("/admin")
def admin_page():
    if not _authorized(): return render_template("admin-login.html")
    return render_template("admin.html")
@admin_bp.post("/api/admin/login")
@csrf.exempt
def admin_login():
    data = _json()
    email = str(data.get("email","")).strip().lower()
    password = data.get("password","")
    expected_email = (os.getenv("AIMAX_ADMIN_EMAIL","") or os.getenv("AIMAX_ADMIN_USERNAME","")).strip().lower()
    expected_password = os.getenv("AIMAX_ADMIN_PASSWORD","")
    if not expected_email or not expected_password:
        return jsonify(ok=False,error="Admin credentials are not configured on the server."),503
    if not isinstance(password,str) or not hmac.compare_digest(email,expected_email) or not hmac.compare_digest(password,expected_password):
        return jsonify(ok=False,error="Invalid administrator credentials."),401
    session.clear()
    session["aimax_admin_authenticated"] = True
    session["aimax_admin_email"] = expected_email
    session.permanent = True
    current_app.permanent_session_lifetime = __import__("datetime").timedelta(hours=8)
    db.session.add(AdminAudit(action="admin.login",actor=expected_email,detail={}))
    db.session.commit()
    return jsonify(ok=True)
@admin_bp.post("/api/admin/logout")
@csrf.exempt
def admin_logout():
    if not _authorized(): return _deny()
    session.clear()
    return jsonify(ok=True)
@admin_bp.get("/api/admin/overview")
def overview():
    if not _authorized(): return _deny()
    counts = {}
    for key in ("command_center","assistant_manager","app_settings","tools","plans","news_feed","appearance","usage_limits","ai_providers","payments","marketplace","support","security","releases"):
        counts[key] = bool(_get(key))
    return jsonify(ok=True, sections=counts, recent=[{"action":x.action,"actor":x.actor,"at":x.created_at.isoformat()} for x in AdminAudit.query.order_by(AdminAudit.created_at.desc()).limit(12)])
@admin_bp.get("/api/admin/settings/<key>")
def get_setting(key):
    if not _authorized(): return _deny()
    if key not in {"command_center","assistant_manager","app_settings","tools","plans","news_feed","appearance","usage_limits","ai_providers","payments","marketplace","support","security","releases","notifications","roles","credits","infrastructure","command","manager","general_settings"}: return jsonify(ok=False,error="Unknown settings section."),404
    defaults = {"command_center":{"overview":True},"assistant_manager":{"enabled":True,"assistants":[]},"app_settings":{"language_default":"en","theme":"black-purple-blue"},"tools":[],"plans":[],"news_feed":{"enabled":False,"title":"AIMAX News","url":"","channel_name":""},"appearance":{"layout":"grid","columns":3},"usage_limits":{"daily_messages":20,"daily_tool_runs":10},"ai_providers":[],"payments":{"provider":"none","enabled":False},"marketplace":{"platform_percent":10,"seller_percent":90,"approval_required":True},"support":{"enabled":False,"contact":""},"security":{"session_hours":8,"require_approval":True},"releases":[],"notifications":[],"roles":["owner","admin","support","moderator","finance"],"credits":{"enabled":True,"default_balance":0},"infrastructure":{},"command":{},"manager":{},"general_settings":{}}
    return jsonify(ok=True,value=_get(key,defaults.get(key,{})))
@admin_bp.post("/api/admin/settings/<key>")
@csrf.exempt
def save_setting(key):
    if not _authorized(): return _deny()
    allowed={"tools","plans","news_feed","appearance","usage_limits","ai_providers","payments","marketplace","support","security","releases","notifications","roles","credits","infrastructure","command","manager","general_settings"}
    if key not in allowed: return jsonify(ok=False,error="Unknown settings section."),404
    value=_json().get("value")
    if value is None: return jsonify(ok=False,error="A value is required."),400
    if key in {"tools","plans","ai_providers","releases","notifications","roles"} and not isinstance(value,list): return jsonify(ok=False,error="This section requires a list."),400
    if key in {"command_center","assistant_manager","app_settings","news_feed","appearance","usage_limits","payments","marketplace","support","security","credits","infrastructure"} and not isinstance(value,dict): return jsonify(ok=False,error="This section requires an object."),400
    if key=="news_feed":
        url=str(value.get("url","")).strip()
        if value.get("enabled"):
            parsed=urlparse(url)
            if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password: return jsonify(ok=False,error="Use a valid HTTPS RSS/Atom URL."),400
            try:
                ips={ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)}
                if not ips or any(not ip.is_global for ip in ips): return jsonify(ok=False,error="Private or local feed hosts are not allowed."),400
            except Exception: return jsonify(ok=False,error="Feed host validation failed."),400
    if key=="marketplace":
        try: a=float(value.get("platform_percent",10)); b=float(value.get("seller_percent",90))
        except Exception: return jsonify(ok=False,error="Commission must be numeric."),400
        if a<0 or b<0 or a>100 or b>100 or abs(a+b-100)>.0001: return jsonify(ok=False,error="Commission shares must total 100%."),400
    if key=="usage_limits":
        try:
            for n in ("daily_messages","daily_tool_runs"):
                value[n]=int(value.get(n,0))
                if value[n]<0 or value[n]>100000: raise ValueError()
        except Exception: return jsonify(ok=False,error="Usage limits must be integers from 0 to 100000."),400
    _set(key,value)
    return jsonify(ok=True,value=value)
@admin_bp.get("/api/admin/news")
def admin_news():
    if not _authorized(): return _deny()
    feed=_get("news_feed",{"enabled":False,"title":"AIMAX News","url":""})
    if not feed.get("enabled") or not feed.get("url"): return jsonify(ok=True,enabled=False,title=feed.get("title","AIMAX News"),items=[])
    try:
        req=urllib.request.Request(feed["url"],headers={"User-Agent":"AIMAX-News/1.0","Accept":"application/rss+xml, application/atom+xml, application/xml"})
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args): return None
        with urllib.request.build_opener(NoRedirect).open(req,timeout=7) as response: raw=response.read(1024*1024+1)
        if len(raw)>1024*1024: raise ValueError()
        root=ET.fromstring(raw); items=[]
        for node in root.findall(".//item")[:12]:
            def val(tag):
                e=node.find(tag); return (e.text or "").strip() if e is not None else ""
            items.append({"title":val("title")[:300],"link":val("link")[:1000],"summary":val("description")[:700],"published":val("pubDate")[:100]})
        return jsonify(ok=True,enabled=True,title=feed.get("title","AIMAX News"),items=items)
    except Exception: return jsonify(ok=False,enabled=True,title=feed.get("title","AIMAX News"),items=[],error="News source unavailable.")
@admin_bp.get("/api/public/news")
def public_news():
    feed=_get("news_feed",{"enabled":False,"title":"AIMAX News","url":""})
    if not feed.get("enabled") or not feed.get("url"): return jsonify(ok=True,enabled=False,items=[])
    try:
        req=urllib.request.Request(feed["url"],headers={"User-Agent":"AIMAX-News/1.0","Accept":"application/rss+xml, application/atom+xml, application/xml"})
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args): return None
        with urllib.request.build_opener(NoRedirect).open(req,timeout=6) as response: raw=response.read(1024*1024+1)
        if len(raw)>1024*1024: raise ValueError()
        root=ET.fromstring(raw); items=[]
        for node in root.findall(".//item")[:8]:
            def val(tag):
                e=node.find(tag); return (e.text or "").strip() if e is not None else ""
            items.append({"title":val("title")[:220],"link":val("link")[:800],"summary":val("description")[:450],"published":val("pubDate")[:80]})
        if not items:
            ns={"a":"http://www.w3.org/2005/Atom"}
            for node in root.findall(".//a:entry",ns)[:8]:
                link=node.find("a:link",ns)
                items.append({"title":node.findtext("a:title",default="",namespaces=ns)[:220],"link":link.get("href","")[:800] if link is not None else "","summary":node.findtext("a:summary",default="",namespaces=ns)[:450],"published":node.findtext("a:updated",default="",namespaces=ns)[:80]})
        return jsonify(ok=True,enabled=True,title=feed.get("title","AIMAX News"),channel_name=feed.get("channel_name",""),items=items)
    except Exception:
        return jsonify(ok=False,enabled=True,items=[],error="News source is temporarily unavailable."),502
