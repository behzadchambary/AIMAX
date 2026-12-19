from flask import Flask, jsonify, render_template
from .config import Config
from .extensions import db, migrate, login_manager, csrf
from .models import User
from .routes import register_routes

def create_app(config_object=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if uri.startswith("postgres://"):
        app.config["SQLALCHEMY_DATABASE_URI"] = uri.replace("postgres://", "postgresql://", 1)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    register_routes(app)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.errorhandler(404)
    def not_found(error):
        return render_template("404.html"), 404

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("Database tables created.")

    @app.cli.command("create-admin")
    def create_admin():
        import getpass
        email = input("Owner email: ").strip().lower()
        password = getpass.getpass("Password (12+ characters): ")
        if len(password) < 12:
            raise SystemExit("Password must be at least 12 characters.")
        if User.query.filter_by(email=email).first():
            raise SystemExit("Email already exists.")
        user = User(email=email, role="owner")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print("Owner account created.")
    return app
