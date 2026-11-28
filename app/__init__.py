from flask import Flask, jsonify
from redis import Redis
from werkzeug.exceptions import HTTPException

from .cli import register_commands
from .config import Config
from .extensions import db, redis_client
from .routes import register_blueprints

BANNER = "INTENTIONALLY VULNERABLE benchmark target (P01). DO NOT DEPLOY."

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cache-Control": "no-store",
}


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    for name in ("SQLALCHEMY_DATABASE_URI", "JWT_PRIVATE_KEY"):
        if not app.config.get(name):
            raise RuntimeError(f"{name} is not configured")

    db.init_app(app)
    app.extensions["redis"] = Redis.from_url(app.config["REDIS_URL"], socket_timeout=2)
    register_blueprints(app)
    register_commands(app)

    @app.after_request
    def add_security_headers(response):
        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        return response

    @app.errorhandler(HTTPException)
    def json_error(exc):
        return jsonify(error=exc.name, detail=exc.description), exc.code

    @app.get("/")
    def index():
        return jsonify(service="tenantledger", notice=BANNER)

    @app.get("/health")
    def health():
        db.session.execute(db.text("SELECT 1"))
        redis_client().ping()
        return jsonify(status="ok")

    app.logger.warning(BANNER)
    return app
