import os
from datetime import timedelta
from flask import Flask, jsonify, send_from_directory
from dotenv import load_dotenv
from .db import init_db
from .routes import api_bp

def create_app():
    load_dotenv()
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    static_dir = os.path.join(root, 'static')
    app = Flask(__name__, static_folder=static_dir, static_url_path='/static')
    secret = os.getenv('SECRET_KEY')
    if not secret and os.getenv('APP_ENV') == 'production':
        raise RuntimeError('SECRET_KEY must be configured in production.')
    app.config.update(
        SECRET_KEY=secret or 'local-development-key-change-before-deploy',
        MAX_CONTENT_LENGTH=int(os.getenv('MAX_UPLOAD_MB', '25')) * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE', 'false').lower() == 'true',
        PERMANENT_SESSION_LIFETIME=timedelta(days=14),
        JSON_SORT_KEYS=False,
    )
    init_db(app)
    app.register_blueprint(api_bp, url_prefix='/api')

    @app.get('/')
    def home(): return send_from_directory(static_dir, 'index.html')

    @app.get('/api/health')
    def health(): return jsonify({'ok': True, 'service': 'AIMAX', 'status': 'operational'})

    return app
