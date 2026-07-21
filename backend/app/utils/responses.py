"""
Standardised JSON response helpers.

Every API endpoint should return through one of these helpers so the
envelope shape is consistent:

    Success:
    {
        "success": true,
        "message": "...",       # optional
        "data":    { ... }      # optional
    }

    Error:
    {
        "success": false,
        "error":   "Short label",
        "message": "Human-readable detail",
        "details": { ... }      # optional — validation errors etc.
    }
"""

from flask import jsonify


# ---------------------------------------------------------------------------
# Success responses
# ---------------------------------------------------------------------------

def success_response(data=None, message: str = None, status_code: int = 200):
    body = {"success": True}
    if message:
        body["message"] = message
    if data is not None:
        body["data"] = data
    return jsonify(body), status_code


def created_response(data=None, message: str = "Resource created successfully."):
    return success_response(data=data, message=message, status_code=201)


# ---------------------------------------------------------------------------
# Error responses
# ---------------------------------------------------------------------------

def error_response(
    error: str,
    message: str,
    status_code: int,
    details=None,
):
    body = {"success": False, "error": error, "message": message}
    if details is not None:
        body["details"] = details
    return jsonify(body), status_code


# --- 400 ----------------------------------------------------------------

def bad_request(message: str = "Bad request.", details=None):
    return error_response("BAD_REQUEST", message, 400, details)


def validation_error(details, message: str = "Validation failed."):
    return error_response("VALIDATION_ERROR", message, 422, details)


# --- 401 ----------------------------------------------------------------

def unauthorized(message: str = "Authentication required."):
    return error_response("UNAUTHORIZED", message, 401)


# --- 403 ----------------------------------------------------------------

def forbidden(message: str = "You do not have permission to perform this action."):
    return error_response("FORBIDDEN", message, 403)


# --- 404 ----------------------------------------------------------------

def not_found(resource: str = "Resource"):
    return error_response("NOT_FOUND", f"{resource} not found.", 404)


# --- 409 ----------------------------------------------------------------

def conflict(message: str = "Resource already exists."):
    return error_response("CONFLICT", message, 409)


# --- 500 ----------------------------------------------------------------

def server_error(message: str = "An unexpected error occurred."):
    return error_response("SERVER_ERROR", message, 500)
