from flask import Flask, render_template

from aimax.config import Config
from aimax.extensions import csrf, db, migrate


def create_app(config_object=Config):
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
        static_url_path="/static",
        instance_relative_config=True,
    )
    app.config.from_object(config_object)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    from aimax.core.routes import core_bp
    from aimax.ai import ai_bp
    from aimax.admin import admin_bp, AdminConfig, AdminAudit
    app.register_blueprint(core_bp, url_prefix="/api/v1")
    app.register_blueprint(ai_bp, url_prefix="/api/v1")
    csrf.exempt(ai_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()

    @app.get("/")
    def home():
        return render_template("index.html")

    return app
