"""AIMAX application factory and service wiring."""
import os
from datetime import timedelta
from flask import Flask, render_template, jsonify
from sqlalchemy import text
from flask_wtf.csrf import CSRFProtect
from .extensions import db, migrate, login_manager
from .models import User, SystemSetting
from .api import api

csrf = CSRFProtect()

@login_manager.user_loader
def load_user(user_id):
    try:
        user=db.session.get(User, int(user_id))
        if user and user.role not in ("owner","admin"):
            disabled=db.session.get(SystemSetting, f"user_disabled:{user.id}")
            if disabled and disabled.value=="true":
                return None
        return user
    except (TypeError, ValueError):
        return None

def create_app(test_config=None):
    app=Flask(__name__,template_folder="../templates",static_folder="../static",static_url_path="/static")
    database_url=os.getenv("DATABASE_URL","sqlite:///aimax.db")
    if database_url.startswith("postgres://"): database_url=database_url.replace("postgres://","postgresql://",1)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY","dev-only-change-this-secret"),
        DEBUG=os.getenv("FLASK_DEBUG","").lower() in {"1","true","yes"},
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        WTF_CSRF_TIME_LIMIT=None,
        SESSION_COOKIE_HTTPONLY=True,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
        SESSION_REFRESH_EACH_REQUEST=False,
        REMEMBER_COOKIE_DURATION=timedelta(days=30),
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SAMESITE="Lax",
        REMEMBER_COOKIE_SECURE=os.getenv("FLASK_ENV")=="production" or bool(os.getenv("RENDER")),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("FLASK_ENV")=="production" or bool(os.getenv("RENDER")),
        AI_PROVIDER_CONFIGURED=bool(os.getenv("AIMAX_AI_BASE_URL") and os.getenv("AIMAX_AI_API_KEY") and os.getenv("AIMAX_AI_MODEL")),
        MAX_CONTENT_LENGTH=25*1024*1024,
    )
    if test_config:
        if isinstance(test_config, type): app.config.from_object(test_config)
        else: app.config.update(test_config)
    db.init_app(app); migrate.init_app(app,db); login_manager.init_app(app); csrf.init_app(app)
    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({"ok":False,"error":"authentication_required","message":"برای ادامه وارد حساب کاربری شوید."}), 401
    app.register_blueprint(api)
    for gateway_endpoint in ("api.sms_gateway_claim", "api.sms_gateway_result", "api.sms_gateway_status"):
        csrf.exempt(app.view_functions[gateway_endpoint])
    # The scheduled backup runner authenticates with a dedicated bearer secret.
    if "api.internal_backup_run" in app.view_functions:
        csrf.exempt(app.view_functions["api.internal_backup_run"])
    @app.get("/")
    def index(): return render_template("index.html")
    @app.get("/api/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))
            database="connected"
        except Exception:
            db.session.rollback()
            database="unavailable"
        dialect=db.engine.dialect.name
        storage_configured=all(os.getenv(key) for key in ("AIMAX_S3_ENDPOINT_URL","AIMAX_S3_BUCKET","AIMAX_S3_ACCESS_KEY_ID","AIMAX_S3_SECRET_ACCESS_KEY"))
        durable_database_configured=dialect=="postgresql"
        warnings=[]
        if dialect=="sqlite" and os.getenv("RENDER"):
            warnings.append("sqlite_on_render_ephemeral_storage")
        if not durable_database_configured:
            warnings.append("persistent_postgresql_not_configured")
        if not storage_configured:
            warnings.append("private_object_storage_not_configured")
        if not app.config["AI_PROVIDER_CONFIGURED"]:
            warnings.append("ai_provider_not_configured")
        return jsonify({
            "ok":database=="connected","service":"AIMAX","database":database,
            "database_engine":dialect,"persistent_database_configured":durable_database_configured,
            "object_storage_configured":storage_configured,
            "provider_configured":app.config["AI_PROVIDER_CONFIGURED"],
            "warnings":warnings
        }),200 if database=="connected" else 503
    @app.errorhandler(404)
    def not_found(error): return jsonify({"ok":False,"error":"not_found"}),404
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Unhandled AIMAX server error")
        return jsonify({"ok":False,"error":"internal_server_error"}),500
    with app.app_context():
        if db.engine.dialect.name == "postgresql":
            # pgvector must exist before SQLAlchemy creates VECTOR(1024) columns.
            db.session.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            db.session.commit()
        db.create_all()
    return app
