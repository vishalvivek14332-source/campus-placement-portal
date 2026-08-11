"""
Flask extension instances + JWT callback registrations.

Instantiated here (without an app bound) and initialized later inside
the application factory (app/__init__.py) via `extension.init_app(app)`.
This pattern avoids circular imports between models, routes, and the
app factory.

JWT Callbacks registered here:
  - expired_token_loader      → 401 with clear message
  - invalid_token_loader      → 422
  - unauthorized_loader       → 401 (no token supplied)
  - revoked_token_loader      → 401 (blocklisted token)
  - needs_fresh_token_loader  → 401
  - user_lookup_loader        → attaches User ORM object to flask.g
"""

from flask import jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_marshmallow import Marshmallow
from flask_socketio import SocketIO

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cors = CORS()
ma = Marshmallow()
socketio = SocketIO(cors_allowed_origins="*")


# ---------------------------------------------------------------------------
# JWT error callbacks
# All return the same envelope shape as app.utils.responses for consistency.
# ---------------------------------------------------------------------------

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({
        "success": False,
        "error": "TOKEN_EXPIRED",
        "message": "Your session has expired. Please log in again.",
    }), 401


@jwt.invalid_token_loader
def invalid_token_callback(error_string):
    return jsonify({
        "success": False,
        "error": "INVALID_TOKEN",
        "message": f"Invalid token: {error_string}",
    }), 422


@jwt.unauthorized_loader
def missing_token_callback(error_string):
    return jsonify({
        "success": False,
        "error": "UNAUTHORIZED",
        "message": "Authentication token is missing.",
    }), 401


@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_payload):
    return jsonify({
        "success": False,
        "error": "TOKEN_REVOKED",
        "message": "This token has been revoked. Please log in again.",
    }), 401


@jwt.needs_fresh_token_loader
def needs_fresh_token_callback(jwt_header, jwt_payload):
    return jsonify({
        "success": False,
        "error": "FRESH_TOKEN_REQUIRED",
        "message": "A fresh login is required for this action.",
    }), 401



