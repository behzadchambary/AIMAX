"""AIMAX application factory."""
from flask import Flask, jsonify, render_template
from .extensions import db, migrate, csrf
from .assistants.routes import assistants_bp
from .auth import auth_bp
from .workspaces import workspace_bp
from .models import User, SubscriptionPlan, InterfaceLanguage, MarketplaceCommission, AdminAppearance, UsageRecord
from .admin import admin_bp
from .personal import personal_bp


def create_app(config_object=None):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_mapping(
        SECRET_KEY="change-me-in-production",
        SQLALCHEMY_DATABASE_URI="sqlite:///aimax.db",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        WTF_CSRF_ENABLED=True,
        AI_PROVIDER="",
        AI_API_KEY="",
        AI_API_URL="",
        AI_MODEL="",
        AI_REQUEST_TIMEOUT=45,
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,
    )
    if config_object:
        app.config.from_object(config_object)
    else:
        import os
        app.config.update(
            SECRET_KEY=os.getenv("SECRET_KEY", app.config["SECRET_KEY"]),
            SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "true").lower() == "true",
            SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", app.config["SQLALCHEMY_DATABASE_URI"]).replace("postgres://", "postgresql://", 1),
            AI_PROVIDER=os.getenv("AI_PROVIDER", ""),
            AI_API_KEY=os.getenv("AI_API_KEY", ""),
            AI_API_URL=os.getenv("AI_API_URL", ""),
            AI_MODEL=os.getenv("AI_MODEL", ""),
            AI_REQUEST_TIMEOUT=int(os.getenv("AI_REQUEST_TIMEOUT", "45")),
        )
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    app.register_blueprint(assistants_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(workspace_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(personal_bp)

    @app.before_request
    def ensure_auth_tables():
        if not app.config.get("TESTING") and not app.config.get("_aimax_tables_ready"):
            db.create_all()
            if InterfaceLanguage.query.count() == 0:
                db.session.add_all([
                    InterfaceLanguage(code="en", name="English", enabled=True, is_default=True, translations={}),
                    InterfaceLanguage(code="fa", name="فارسی", enabled=True, is_default=False, translations={})
                ])
            if MarketplaceCommission.query.count() == 0:
                db.session.add(MarketplaceCommission(platform_percent=10.0, seller_percent=90.0))
            if SubscriptionPlan.query.count() == 0:
                db.session.add_all([
                    SubscriptionPlan(code="free", title="Free", description="Free starter access. Configure usage limits in the admin panel.", price_toman=0, duration_days=30, enabled=True, features=["Basic access"], limits={"daily_chat_messages": 10}, sort_order=0),
                    SubscriptionPlan(code="pro", title="Pro", description="Configure this plan before publishing.", price_toman=0, duration_days=30, enabled=False, features=[], limits={}, sort_order=1),
                    SubscriptionPlan(code="pro_plus", title="Pro Plus", description="Configure this plan before publishing.", price_toman=0, duration_days=30, enabled=False, features=[], limits={}, sort_order=2),
                    SubscriptionPlan(code="premium", title="Premium", description="Configure this plan before publishing.", price_toman=0, duration_days=30, enabled=False, features=[], limits={}, sort_order=3)
                ])
            db.session.commit()
            app.config["_aimax_tables_ready"] = True

    @app.before_request
    def bootstrap_owner():
        import os
        email = os.getenv("AIMAX_ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("AIMAX_ADMIN_PASSWORD", "")
        if email and password and not app.config.get("_aimax_owner_bootstrapped"):
            with app.app_context():
                user = User.query.filter_by(email=email).first()
                if not user:
                    user = User(email=email, display_name="AIMAX Owner", role="owner")
                    user.set_password(password)
                    db.session.add(user); db.session.commit()
                elif user.role not in ("owner", "admin"):
                    user.role = "owner"; db.session.commit()
            app.config["_aimax_owner_bootstrapped"] = True

    @app.context_processor
    def inject_csrf_token():
        from flask_wtf.csrf import generate_csrf
        return {"csrf_token": generate_csrf}

    def health_payload():
        return {
            "ok": True,
            "service": "aimax",
            "assistant_provider_configured": bool(
                app.config.get("AI_API_URL")
                and app.config.get("AI_API_KEY")
                and app.config.get("AI_MODEL")
            ),
        }

    @app.get("/health")
    @app.get("/api/health")
    def health():
        return jsonify(health_payload())

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
