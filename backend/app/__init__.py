"""
Application factory for the Campus Placement Portal backend.

Usage:
    from app import create_app
    app = create_app()
"""

from flask import Flask, jsonify

from app.config import config_by_name
from app.extensions import db, migrate, jwt, cors, ma, socketio


def create_app(config_name=None):
    """Create and configure the Flask application instance."""
    import os

    app = Flask(__name__)
    app.url_map.strict_slashes = False

    config_name = config_name or os.getenv("FLASK_ENV", "development")
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))

    _init_extensions(app)
    _import_models()
    _import_socket_events()
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_health_check(app)

    with app.app_context():
        try:
            db.create_all()
        except Exception:
            pass

    return app


def _import_socket_events():
    """Import socket events handlers."""
    import app.socket_events  # noqa: F401


def _import_models():
    """
    Force-import all model modules so SQLAlchemy's mapper registry is
    fully populated before Flask-Migrate inspects it.  Must be called
    inside an application context (after db.init_app).
    """
    import app.models  # noqa: F401  — triggers app/models/__init__.py


def _init_extensions(app):
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    ma.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )
    socketio.init_app(app, cors_allowed_origins="*")


def _register_blueprints(app):
    from app.routes.auth_routes import auth_bp
    from app.routes.student_routes import student_bp
    from app.routes.company_routes import company_bp
    from app.routes.job_routes import job_bp
    from app.routes.application_routes import application_bp
    from app.routes.interview_routes import interview_bp
    from app.routes.notification_routes import notification_bp
    from app.routes.admin_routes import admin_bp
    app.register_blueprint(auth_bp,        url_prefix="/api/auth")
    app.register_blueprint(student_bp,     url_prefix="/api/students")
    app.register_blueprint(company_bp,     url_prefix="/api/companies")
    app.register_blueprint(job_bp,         url_prefix="/api/jobs")
    app.register_blueprint(application_bp, url_prefix="/api/applications")
    app.register_blueprint(interview_bp,   url_prefix="/api/interviews")
    app.register_blueprint(notification_bp, url_prefix="/api/notifications")
    app.register_blueprint(admin_bp,        url_prefix="/api/admin")



def _register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_server_error(_error):
        return jsonify({"error": "Internal server error"}), 500

    @app.errorhandler(422)
    def unprocessable_entity(error):
        return jsonify({"error": "Unprocessable entity", "details": str(error)}), 422


def _register_health_check(app):
    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok", "service": "campus-placement-portal-api"}), 200
