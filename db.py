import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def init_db(app):
    database_url = os.getenv('DATABASE_URL', 'sqlite:///aimax.db')
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}
    db.init_app(app)
    with app.app_context():
        from . import models  # noqa: F401
        db.create_all()
        admin_name = os.getenv('ADMIN_USERNAME', '').strip()
        admin_password = os.getenv('ADMIN_PASSWORD', '')
        if admin_name and admin_password and len(admin_password) >= 10:
            from .models import User
            from .security import hash_password
            if not User.query.filter_by(username=admin_name).first():
                db.session.add(User(username=admin_name, password_hash=hash_password(admin_password), role='admin'))
                db.session.commit()
