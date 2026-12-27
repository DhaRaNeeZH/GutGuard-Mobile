"""GutGuard Mobile — Flask Application Factory.

Initializes extensions, configures local development CORS,
registers models, JWT token verification, and API blueprints.
"""
import sys
from datetime import datetime, timezone
from sqlite3 import Connection as SQLite3Connection
from flask import Flask, jsonify
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.exceptions import HTTPException

# Ensure both package names share the identical package entry in sys.modules
sys.modules.setdefault("app", sys.modules[__name__])
sys.modules.setdefault("backend.app", sys.modules[__name__])

from .config import get_config
from .extensions import db, migrate, jwt, cors


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable SQLite foreign key support during local development and testing."""
    if isinstance(dbapi_connection, SQLite3Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(config_name=None) -> Flask:
    """Create and configure the Flask REST API app."""
    app = Flask(__name__)
    config_obj = get_config(config_name)
    app.config.from_object(config_obj)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # Import models so SQLAlchemy metadata registers all 13 tables
    with app.app_context():
        from . import models  # noqa: F401
        from .models import User, Role

        # In SQLite development mode: ensure tables and baseline roles exist
        if app.config.get("USE_SQLITE") and not app.config.get("TESTING"):
            db.create_all()
            if not Role.query.filter_by(name="student").first():
                db.session.add(Role(name="student"))
            if not Role.query.filter_by(name="admin").first():
                db.session.add(Role(name="admin"))
            db.session.commit()

        # Register JWT token version invalidation loader
        @jwt.token_in_blocklist_loader
        def check_if_token_revoked(jwt_header, jwt_payload: dict) -> bool:
            """Validate token_version against database. Revokes token if version mismatched."""
            user_id = jwt_payload.get("sub")
            token_version = jwt_payload.get("token_version")
            if user_id is None or token_version is None:
                return True
            user = db.session.get(User, int(user_id))
            if not user or not user.is_active:
                return True
            return user.token_version != token_version

        @jwt.user_lookup_loader
        def user_lookup_callback(_jwt_header, jwt_data):
            identity = jwt_data.get("sub")
            if identity is None:
                return None
            return db.session.get(User, int(identity))

    # Register API Blueprints
    from .routes.auth import auth_bp
    from .routes.catalogue import catalogue_bp
    from .routes.meals import meals_bp
    from .routes.dashboard import dashboard_bp
    from .routes.water import water_bp
    from .routes.stress import stress_bp
    from .routes.symptoms import symptoms_bp
    from .routes.reminders import reminders_bp
    from .routes.insights import insights_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(catalogue_bp)
    app.register_blueprint(meals_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(water_bp)
    app.register_blueprint(stress_bp)
    app.register_blueprint(symptoms_bp)
    app.register_blueprint(reminders_bp)
    app.register_blueprint(insights_bp)

    # Register Health Check Endpoint
    @app.route("/api/health", methods=["GET"])
    def health_check():
        """Health check endpoint to verify server and network status."""
        return jsonify({
            "status": "ok",
            "service": "GutGuard Mobile REST API",
            "version": "1.0.0",
            "environment": app.config.get("FLASK_ENV", "development"),
            "database_driver": "SQLite (Dev Fallback)" if app.config.get("USE_SQLITE") else "MySQL (utf8mb4)",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Backend is active and ready for Flutter mobile requests."
        }), 200

    # Global JSON error handlers
    @app.errorhandler(400)
    def handle_bad_request(e):
        desc = getattr(e, "description", "Bad request")
        return jsonify({"error": desc, "status_code": 400}), 400

    @app.errorhandler(401)
    def handle_unauthorized(e):
        desc = getattr(e, "description", "Unauthorized")
        return jsonify({"error": desc, "status_code": 401}), 401

    @app.errorhandler(403)
    def handle_forbidden(e):
        desc = getattr(e, "description", "Forbidden")
        return jsonify({"error": desc, "status_code": 403}), 403

    @app.errorhandler(404)
    def handle_not_found(e):
        return jsonify({"error": "Resource not found", "status_code": 404}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(e):
        return jsonify({"error": "Method not allowed", "status_code": 405}), 405

    @app.errorhandler(500)
    def handle_server_error(e):
        app.logger.error(f"Internal Server Error: {e}")
        return jsonify({"error": "An internal server error occurred", "status_code": 500}), 500

    @app.errorhandler(Exception)
    def handle_unhandled_exception(e):
        if isinstance(e, HTTPException):
            return jsonify({
                "error": e.description,
                "status_code": e.code,
            }), e.code
        app.logger.exception(f"Unhandled Exception: {e}")
        return jsonify({
            "error": "An internal server error occurred",
            "status_code": 500,
        }), 500

    return app
