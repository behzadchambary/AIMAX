"""AIMAX Flask application package.

This bootstrap makes the current frontend deployable while backend modules
and real AI-provider integrations are added incrementally.
"""
import os

from flask import Flask, jsonify, render_template
from flask_wtf.csrf import CSRFProtect


csrf = CSRFProtect()


def create_app(test_config=None):
    """Create and configure the AIMAX Flask application."""
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
        static_url_path="/static",
    )

    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-this-secret"),
        DEBUG=os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"},
        WTF_CSRF_TIME_LIMIT=None,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("FLASK_ENV") == "production",
    )

    if test_config:
        app.config.update(test_config)

    csrf.init_app(app)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify({
            "ok": True,
            "service": "AIMAX",
            "status": "running",
            "ai_provider": "not_configured",
        }), 200

    @app.post("/api/chat")
    def chat():
        # Deliberately do not fabricate an AI response. Connect a real provider
        # and server-side conversation handler before enabling live chat.
        return jsonify({
            "ok": False,
            "error": "provider_not_configured",
            "message": "سرویس هوش مصنوعی هنوز به ارائه‌دهنده واقعی متصل نشده است.",
        }), 503

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"ok": False, "error": "not_found"}), 404

    @app.errorhandler(500)
    def internal_error(_error):
        app.logger.exception("Unhandled AIMAX server error")
        return jsonify({"ok": False, "error": "internal_server_error"}), 500

    return app
