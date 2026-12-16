
import os
from flask import Flask, jsonify, send_from_directory
from dotenv import load_dotenv
from .db import init_db
from .routes import api_bp

def create_app():
    load_dotenv()

    app = Flask(
        __name__,
        static_folder="../static",
        static_url_path="/static"
    )

    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY",
        "development-only-change-me"
    )

    app.config["MAX_CONTENT_LENGTH"] = (
        int(os.getenv("MAX_UPLOAD_MB", "25")) * 1024 * 1024
    )

    app.register_blueprint(api_bp, url_prefix="/api")
    init_db(app)

    @app.get("/")
    def home():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify({
            "ok": True,
            "service": "AIMAX",
            "status": "starter"
        })

    return app
  
