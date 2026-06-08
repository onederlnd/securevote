from flask import Flask
from flask_restx import Api
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman

from app.db.session import db
from app.config import Config
from app.auth.routes import ns as auth_ns
from app.ballots.routes import ns as ballots_ns
from app.admin.routes import ns as admin_ns


def create_app(config=None):
    app = Flask(__name__)

    app.config.from_object(config or Config)

    db.init_app(app)

    JWTManager(app)

    limiter = Limiter(key_func=get_remote_address)
    limiter.init_app(app)

    Talisman(
        app,
        force_https=app.config.get("TALISMAN_FORCE_HTTPS", True),
        content_security_policy=app.config.get(
            "TALISMAN_CSP", {"default-scr": "'self'"}
        ),
    )

    api = Api(app, prefix="/api")
    api.add_namespace(auth_ns)
    api.add_namespace(ballots_ns)
    api.add_namespace(admin_ns)

    # 5. Return app
    return app
