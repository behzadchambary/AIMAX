"""AIMAX application factory and service wiring."""
import os
from datetime import timedelta
from flask import Flask, render_template, jsonify
from sqlalchemy import text
from flask_wtf.csrf import CSRFProtect
from .extensions import db, migrate, login_manager
from .models import User, SystemSetting
from .api import api
from .providers import provider_configured
from .titan_local import local_model_configured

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
        AI_PROVIDER_CONFIGURED=(local_model_configured() if os.getenv("AIMAX_TITAN_ENGINE", "self_hosted").strip().lower() == "self_hosted" else provider_configured("text")),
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
    def dependency_status():
        status={}
        try:
            db.session.execute(text("SELECT 1"))
            status["database"]="connected"
        except Exception:
            db.session.rollback()
            status["database"]="unavailable"
        dialect=db.engine.dialect.name
        storage_configured=all(os.getenv(key) for key in ("AIMAX_S3_ENDPOINT_URL","AIMAX_S3_BUCKET","AIMAX_S3_ACCESS_KEY_ID","AIMAX_S3_SECRET_ACCESS_KEY"))
        status["object_storage"]="configured" if storage_configured else "not_configured"
        status["ai_provider"]="configured" if app.config["AI_PROVIDER_CONFIGURED"] else "not_configured"
        status["ai_runtime"]="self_hosted" if os.getenv("AIMAX_TITAN_ENGINE", "self_hosted").strip().lower() == "self_hosted" else "provider_compatibility"
        status["database_engine"]=dialect
        status["persistent_database_configured"]=dialect=="postgresql"
        return status

    @app.get("/api/health")
    def health():
        # Liveness only: optional provider/storage outages must not cause Render
        # to restart an otherwise-running web process.
        status=dependency_status()
        warnings=[]
        if status["database"]!="connected": warnings.append("database_unavailable")
        if status["database_engine"]=="sqlite" and os.getenv("RENDER"): warnings.append("sqlite_on_render_ephemeral_storage")
        if not status["persistent_database_configured"]: warnings.append("persistent_postgresql_not_configured")
        if status["object_storage"]!="configured": warnings.append("private_object_storage_not_configured")
        if status["ai_provider"]!="configured": warnings.append("ai_provider_not_configured")
        return jsonify({"ok":True,"live":True,"service":"AIMAX","dependencies":status,"warnings":warnings}),200

    @app.get("/api/ready")
    def readiness():
        status=dependency_status()
        ready=status["database"]=="connected"
        return jsonify({"ok":ready,"ready":ready,"service":"AIMAX","dependencies":status}),200 if ready else 503

    @app.errorhandler(404)
    def not_found(error): return jsonify({"ok":False,"error":"not_found"}),404
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Unhandled AIMAX server error")
        return jsonify({"ok":False,"error":"internal_server_error"}),500
    with app.app_context():
        if db.engine.dialect.name == "postgresql":
            # pgvector is an optional capability. Its outage/missing extension
            # must not prevent the core app from starting.
            try:
                db.session.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                db.session.commit()
            except Exception:
                db.session.rollback()
                app.logger.exception("Optional pgvector initialization failed; core app will continue.")
        db.create_all()
    return app
