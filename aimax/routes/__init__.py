from .health import bp as health_bp
from .auth import bp as auth_bp
from .admin import bp as admin_bp
from .tools import bp as tools_bp
from .market import bp as market_bp
from .billing import bp as billing_bp
from .files import bp as files_bp
def register_routes(app):
    for bp, prefix in [(health_bp, None), (auth_bp, "/api/auth"), (admin_bp, "/api/admin"),
                       (tools_bp, "/api/tools"), (market_bp, "/api/market"),
                       (billing_bp, "/api/billing"), (files_bp, "/api/files")]:
        app.register_blueprint(bp, url_prefix=prefix)
