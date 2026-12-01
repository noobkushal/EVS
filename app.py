"""Main Flask application factory and entry point for EcoLoop."""

import logging
import os

# Avoid Windows Smart App Control blocking unsigned SQLAlchemy C-extension .pyd DLLs
if os.name == "nt":
    os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from flask import Flask, jsonify, request
from flask_cors import CORS

from config import Config
from database.db import db, init_db
from routes.calculations import calculations_bp
from routes.dashboard import dashboard_bp
from routes.evidence import evidence_bp
from routes.products import products_bp
from routes.scenarios import scenarios_bp
from services.validation import ValidationError

logger = logging.getLogger(__name__)


def create_app(config_class=Config, seed_db: bool = True) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_class)

    CORS(app, resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}})
    db.init_app(app)

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(calculations_bp)
    app.register_blueprint(scenarios_bp)
    app.register_blueprint(evidence_bp)

    register_error_handlers(app)
    init_db(app, seed_if_empty=seed_db)

    return app


def register_error_handlers(app: Flask) -> None:
    """Register clean JSON error handlers for API routes without exposing internals."""

    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError):
        return jsonify({"error": err.message, "field": err.field}), 400

    @app.errorhandler(404)
    def handle_not_found(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Requested endpoint or resource was not found."}), 404
        return jsonify({"error": "Page not found."}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        return jsonify({"error": "HTTP method not allowed on this endpoint."}), 405

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        logger.exception("Unhandled error during request: %s", err)
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected internal error occurred."}), 500
        return jsonify({"error": "Internal Server Error"}), 500


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=application.config.get("HOST", "127.0.0.1"),
        port=application.config.get("PORT", 5000),
        debug=application.config.get("DEBUG", True),
    )
