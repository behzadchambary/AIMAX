"""Read-only administrative APIs for AIMAX."""
import re
import socket
import ipaddress
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from flask import Blueprint, jsonify, request, session
from sqlalchemy import func, or_
from .extensions import db
from .models import User, SubscriptionPlan, InterfaceLanguage, MarketplaceCommission, AdminAppearance, UsageRecord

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


@admin_bp.post("/users/<int:user_id>/status")
def update_user_status(user_id):
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    target = db.session.get(User, user_id)
    if not target:
        return jsonify(ok=False, error="User not found."), 404
    if target.role == "owner" or target.id == actor.id:
        return jsonify(ok=False, error="You cannot suspend an owner or your own account."), 403
    if actor.role != "owner" and target.role == "admin":
        return jsonify(ok=False, error="Only the owner can manage administrator accounts."), 403
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("active"), bool):
        return jsonify(ok=False, error="A boolean active value is required."), 400
    target.is_active = data["active"]
    db.session.commit()
    return jsonify(ok=True, user={"id": target.id, "active": target.is_active})


@admin_bp.delete("/users/<int:user_id>")
def delete_user(user_id):
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    target = db.session.get(User, user_id)
    if not target:
        return jsonify(ok=False, error="User not found."), 404
    if target.role == "owner" or target.id == actor.id:
        return jsonify(ok=False, error="You cannot delete an owner or your own account."), 403
    if actor.role != "owner" and target.role == "admin":
        return jsonify(ok=False, error="Only the owner can delete administrator accounts."), 403
    if target.role == "admin" and actor.role != "owner":
        return jsonify(ok=False, error="Only the owner can delete administrator accounts."), 403
    db.session.delete(target)
    db.session.commit()
    return jsonify(ok=True, deleted_user_id=user_id)


def _plan_dict(p):
    return {"id": p.id, "code": p.code, "title": p.title, "description": p.description,
            "price_toman": p.price_toman, "duration_days": p.duration_days,
            "enabled": p.enabled, "features": p.features or [], "limits": p.limits or {},
            "checkout_url": p.checkout_url, "payment_instructions": p.payment_instructions,
            "sort_order": p.sort_order}


@admin_bp.get("/subscription-plans")
def list_subscription_plans():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    rows = SubscriptionPlan.query.order_by(SubscriptionPlan.sort_order, SubscriptionPlan.id).all()
    return jsonify(ok=True, plans=[_plan_dict(x) for x in rows])


@admin_bp.post("/subscription-plans")
def save_subscription_plan():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    data = request.get_json(silent=True) or {}
    code = str(data.get("code", "")).strip().lower()
    title = str(data.get("title", "")).strip()
    if not code or len(code) > 48 or not code.replace("_", "").replace("-", "").isalnum():
        return jsonify(ok=False, error="Use a valid unique plan code."), 400
    if not title or len(title) > 100:
        return jsonify(ok=False, error="Plan title is required (max 100 characters)."), 400
    try:
        price = int(data.get("price_toman", 0)); days = int(data.get("duration_days", 30))
        order = int(data.get("sort_order", 0))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Price, duration and order must be numbers."), 400
    if price < 0 or days < 1 or days > 3650:
        return jsonify(ok=False, error="Price must be non-negative and duration 1–3650 days."), 400
    plan = SubscriptionPlan.query.filter_by(code=code).first()
    if not plan:
        plan = SubscriptionPlan(code=code, title=title)
        db.session.add(plan)
    plan.title = title
    plan.description = str(data.get("description", ""))[:4000]
    plan.price_toman = price
    plan.duration_days = days
    plan.enabled = bool(data.get("enabled", True))
    plan.features = data.get("features") if isinstance(data.get("features"), list) else []
    plan.limits = data.get("limits") if isinstance(data.get("limits"), dict) else {}
    plan.checkout_url = str(data.get("checkout_url", ""))[:1000]
    plan.payment_instructions = str(data.get("payment_instructions", ""))[:4000]
    plan.sort_order = order
    db.session.commit()
    return jsonify(ok=True, plan=_plan_dict(plan))


@admin_bp.get("/languages")
def admin_languages():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    rows = InterfaceLanguage.query.order_by(InterfaceLanguage.name).all()
    return jsonify(ok=True, languages=[{"code": x.code, "name": x.name, "enabled": x.enabled,
                                        "is_default": x.is_default, "translations": x.translations or {}}
                                       for x in rows])


@admin_bp.post("/languages")
def save_interface_language():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    data = request.get_json(silent=True) or {}
    code = str(data.get("code", "")).strip().lower()
    name = str(data.get("name", "")).strip()
    if not code or len(code) > 12 or not code.replace("-", "").isalnum() or not name:
        return jsonify(ok=False, error="A valid language code and name are required."), 400
    lang = InterfaceLanguage.query.filter_by(code=code).first()
    if not lang:
        lang = InterfaceLanguage(code=code, name=name); db.session.add(lang)
    lang.name = name
    lang.enabled = bool(data.get("enabled", True))
    lang.is_default = bool(data.get("is_default", False))
    lang.translations = data.get("translations") if isinstance(data.get("translations"), dict) else {}
    if lang.is_default:
        InterfaceLanguage.query.filter(InterfaceLanguage.code != code).update({"is_default": False})
    db.session.commit()
    return jsonify(ok=True, language={"code": lang.code, "name": lang.name, "enabled": lang.enabled,
                                      "is_default": lang.is_default, "translations": lang.translations or {}})


@admin_bp.get("/public-languages")
def public_languages():
    rows = InterfaceLanguage.query.filter_by(enabled=True).order_by(InterfaceLanguage.name).all()
    return jsonify(ok=True, languages=[{"code": x.code, "name": x.name, "is_default": x.is_default,
                                        "translations": x.translations or {}} for x in rows])


@admin_bp.get("/public-subscription-plans")
def public_subscription_plans():
    rows = SubscriptionPlan.query.filter_by(enabled=True).order_by(SubscriptionPlan.sort_order, SubscriptionPlan.id).all()
    return jsonify(ok=True, plans=[{"code": x.code, "title": x.title, "description": x.description,
                                    "price_toman": x.price_toman, "duration_days": x.duration_days,
                                    "features": x.features or [], "limits": x.limits or {},
                                    "checkout_url": x.checkout_url, "payment_instructions": x.payment_instructions}
                                   for x in rows])


@admin_bp.get("/marketplace/commission")
def get_marketplace_commission():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    row = MarketplaceCommission.query.order_by(MarketplaceCommission.id.asc()).first()
    if not row:
        row = MarketplaceCommission(platform_percent=10.0, seller_percent=90.0)
        db.session.add(row); db.session.commit()
    return jsonify(ok=True, platform_percent=row.platform_percent, seller_percent=row.seller_percent,
                   updated_at=row.updated_at.isoformat())


@admin_bp.post("/marketplace/commission")
def save_marketplace_commission():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    data = request.get_json(silent=True) or {}
    try:
        platform = float(data.get("platform_percent"))
        seller = float(data.get("seller_percent"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Commission percentages must be numeric."), 400
    if not (0 <= platform <= 100 and 0 <= seller <= 100) or abs(platform + seller - 100) > 0.0001:
        return jsonify(ok=False, error="Platform and seller shares must be between 0 and 100 and total exactly 100%."), 400
    row = MarketplaceCommission.query.order_by(MarketplaceCommission.id.asc()).first()
    if not row:
        row = MarketplaceCommission(); db.session.add(row)
    row.platform_percent = platform
    row.seller_percent = seller
    db.session.commit()
    return jsonify(ok=True, platform_percent=row.platform_percent, seller_percent=row.seller_percent)


@admin_bp.get("/appearance")
def get_appearance():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    row = AdminAppearance.query.first()
    return jsonify(ok=True, settings=(row.settings or {}) if row else {}, tools=(row.tools or []) if row else [])


@admin_bp.post("/appearance")
def save_appearance():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    data = request.get_json(silent=True) or {}
    settings = data.get("settings")
    tools = data.get("tools")
    if not isinstance(settings, dict) or not isinstance(tools, list) or len(tools) > 100:
        return jsonify(ok=False, error="Settings must be an object and tools must be a list (maximum 100)."), 400
    allowed = {"background", "panel", "panel2", "text", "muted", "blue", "purple", "layout", "columns"}
    clean = {}
    for key in allowed:
        value = settings.get(key)
        if key == "layout":
            if value not in ("grid", "list", "compact"): return jsonify(ok=False, error="Invalid layout."), 400
            clean[key] = value
        elif key == "columns":
            try: clean[key] = max(1, min(6, int(value)))
            except (TypeError, ValueError): return jsonify(ok=False, error="Columns must be a number."), 400
        elif value is not None:
            value = str(value)
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", value): return jsonify(ok=False, error="Colors must be six-digit hex values."), 400
            clean[key] = value
    seen = set(); normalized = []
    for item in tools:
        if not isinstance(item, dict): return jsonify(ok=False, error="Each tool must be an object."), 400
        code = str(item.get("code", "")).strip().lower()
        title = str(item.get("title", "")).strip()
        desc = str(item.get("description", "")).strip()
        icon = str(item.get("icon", "✦"))[:8]
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,47}", code) or code in seen or not title or len(title) > 100:
            return jsonify(ok=False, error="Tool codes must be unique valid identifiers and titles are required."), 400
        seen.add(code)
        normalized.append({"code": code, "title": title, "description": desc[:300], "icon": icon, "enabled": bool(item.get("enabled", True)), "order": len(normalized)})
    row = AdminAppearance.query.first()
    if not row:
        row = AdminAppearance(); db.session.add(row)
    row.settings = clean; row.tools = normalized
    db.session.commit()
    return jsonify(ok=True, settings=clean, tools=normalized)


@admin_bp.get("/public-appearance")
def public_appearance():
    row = AdminAppearance.query.first()
    return jsonify(ok=True, settings=(row.settings or {}) if row else {},
                   tools=[x for x in (row.tools or []) if x.get("enabled", True)] if row else [])


@admin_bp.get("/usage-limits")
def get_usage_limits():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    row = AdminAppearance.query.first()
    settings = (row.settings or {}) if row else {}
    limits = settings.get("usage_limits") or {"daily_messages": 20, "daily_tool_runs": 10}
    return jsonify(ok=True, limits=limits)


@admin_bp.post("/usage-limits")
def save_usage_limits():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    data = request.get_json(silent=True) or {}
    try:
        messages = int(data.get("daily_messages"))
        runs = int(data.get("daily_tool_runs"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Limits must be whole numbers."), 400
    if not (0 <= messages <= 100000 and 0 <= runs <= 100000):
        return jsonify(ok=False, error="Limits must be between 0 and 100000. Use 0 for unlimited."), 400
    row = AdminAppearance.query.first()
    if not row:
        row = AdminAppearance(settings={}, tools=[]); db.session.add(row)
    settings = dict(row.settings or {})
    settings["usage_limits"] = {"daily_messages": messages, "daily_tool_runs": runs}
    row.settings = settings
    db.session.commit()
    return jsonify(ok=True, limits=settings["usage_limits"])


@admin_bp.get("/usage")
def get_usage_overview():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403 if session.get("user_id") else 401
    from datetime import date
    today = date.today().isoformat()
    rows = UsageRecord.query.filter_by(usage_date=today).order_by(UsageRecord.updated_at.desc()).limit(100).all()
    return jsonify(ok=True, usage=[{"user_id": x.user_id, "messages": x.messages, "tool_runs": x.tool_runs, "per_tool": x.per_tool or {}} for x in rows])


def _news_feed_settings():
    row = AdminAppearance.query.first()
    settings = (row.settings or {}) if row else {}
    return settings.get("news_feed") or {"enabled": False, "title": "AIMAX News", "url": ""}


@admin_bp.get("/news-feed")
def get_news_feed_settings():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403
    return jsonify(ok=True, feed=_news_feed_settings())


@admin_bp.post("/news-feed")
def save_news_feed_settings():
    actor = require_admin()
    if not actor:
        return jsonify(ok=False, error="Administrator access required."), 403
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "AIMAX News")).strip()[:100]
    url = str(data.get("url", "")).strip()
    enabled = bool(data.get("enabled", False))
    if enabled:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            return jsonify(ok=False, error="Use a valid HTTPS RSS/Atom feed URL."), 400
        try:
            addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
            if not addresses or any(ipaddress.ip_address(x[4][0]).is_private or ipaddress.ip_address(x[4][0]).is_loopback or ipaddress.ip_address(x[4][0]).is_link_local or ipaddress.ip_address(x[4][0]).is_reserved for x in addresses):
                return jsonify(ok=False, error="Private or local feed hosts are not allowed."), 400
        except (OSError, ValueError):
            return jsonify(ok=False, error="Feed host could not be validated."), 400
    row = AdminAppearance.query.first()
    if row is None:
        row = AdminAppearance(settings={}, tools=[])
        db.session.add(row)
    settings = dict(row.settings or {})
    settings["news_feed"] = {"enabled": enabled, "title": title or "AIMAX News", "url": url}
    row.settings = settings
    db.session.commit()
    return jsonify(ok=True, feed=settings["news_feed"])


@admin_bp.get("/public-news")
def public_news():
    feed = _news_feed_settings()
    if not feed.get("enabled") or not feed.get("url"):
        return jsonify(ok=True, enabled=False, title=feed.get("title", "AIMAX News"), items=[])
    parsed = urlparse(feed["url"])
    try:
        req = urllib.request.Request(feed["url"], headers={"User-Agent": "AIMAX-News/1.0", "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"})
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        with opener.open(req, timeout=7) as response:
            raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError("Feed is too large.")
        root = ET.fromstring(raw)
        items = []
        for node in root.findall(".//item")[:12]:
            def val(tag):
                el = node.find(tag)
                return (el.text or "").strip() if el is not None else ""
            items.append({"title": val("title")[:300], "link": val("link")[:1000], "summary": val("description")[:700], "published": val("pubDate")[:100]})
        if not items:
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for node in root.findall(".//a:entry", ns)[:12]:
                title = node.findtext("a:title", default="", namespaces=ns)
                summary = node.findtext("a:summary", default="", namespaces=ns) or node.findtext("a:content", default="", namespaces=ns)
                link_node = node.find("a:link", ns)
                items.append({"title": title[:300], "link": link_node.get("href", "")[:1000] if link_node is not None else "", "summary": summary[:700], "published": node.findtext("a:updated", default="", namespaces=ns)[:100]})
        return jsonify(ok=True, enabled=True, title=feed.get("title", "AIMAX News"), items=items)
    except Exception:
        return jsonify(ok=False, enabled=True, title=feed.get("title", "AIMAX News"), items=[], error="News feed is temporarily unavailable.")
