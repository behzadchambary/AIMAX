"""AIMAX application factory."""
from flask import Flask, jsonify, render_template
from .extensions import db, migrate, csrf
from .assistants.routes import assistants_bp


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
    )
    if config_object:
        app.config.from_object(config_object)
    else:
        import os
        app.config.update(
            SECRET_KEY=os.getenv("SECRET_KEY", app.config["SECRET_KEY"]),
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

    @app.context_processor
    def inject_csrf_token():
        from flask_wtf.csrf import generate_csrf
        return {"csrf_token": generate_csrf}

    @app.get("/health")
    def health():
        return jsonify({"ok": True, "service": "aimax", "assistant_provider_configured": bool(app.config.get("AI_API_URL") and app.config.get("AI_API_KEY") and app.config.get("AI_MODEL"))})

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
