"""
API Gateway — Application Factory
Central entry point. Registers all route blueprints, middleware, and extensions.
"""

from dotenv import load_dotenv
load_dotenv()

import os
import logging

from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_mail import Mail
from pymongo import MongoClient
from datetime import timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Extensions (initialised once, bound in create_app)
jwt = JWTManager()
mail = Mail()


def create_app():
    app = Flask(__name__)

    # ── CORS ──────────────────────────────────────────────────────
    CORS(app, supports_credentials=True)

    # ── JWT ───────────────────────────────────────────────────────
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "default-secret-key")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(days=1)
    app.config["JWT_TOKEN_LOCATION"] = ["cookies"]
    app.config["JWT_COOKIE_CSRF_PROTECT"] = False
    jwt.init_app(app)

    # ── Mail ──────────────────────────────────────────────────────
    app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", 587))
    app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "True") == "True"
    app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
    app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
    mail.init_app(app)

    # ── MongoDB ───────────────────────────────────────────────────
    mongo_uri = os.getenv("MONGO_URI", "mongodb://mongo:27017/")
    app.mongo_client = MongoClient(mongo_uri)
    app.db = app.mongo_client["subdomain_scanner"]
    app.config["MONGO_DB"] = app.db

    # ── Register blueprints ───────────────────────────────────────
    from app.routes.auth import auth_bp
    from app.routes.scans import scans_bp
    from app.routes.assets import assets_bp
    from app.routes.results import results_bp
    from app.routes.stats import stats_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(scans_bp)
    app.register_blueprint(assets_bp)
    app.register_blueprint(results_bp)
    app.register_blueprint(stats_bp)

    # ── Health endpoint ───────────────────────────────────────────
    @app.route("/health")
    def health():
        return jsonify({"status": "healthy", "service": "api-gateway"})

    logger.info("API Gateway initialised")
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=4000, debug=True)
