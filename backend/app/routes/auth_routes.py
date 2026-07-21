"""
Authentication Blueprint  —  /api/auth/*

Routes are intentionally thin: parse request → validate schema →
call service → translate result/exception to HTTP response.

Endpoints:
    POST   /api/auth/register/student   Register a new student account
    POST   /api/auth/register/company   Register a new company account
    POST   /api/auth/login              Login (all roles)
    POST   /api/auth/login/admin        Admin-only login
    POST   /api/auth/refresh            Refresh access token
    POST   /api/auth/logout             Invalidate current tokens (client-side)
    POST   /api/auth/change-password    Change password (authenticated)
    GET    /api/auth/me                 Get current user profile (authenticated)
"""

from marshmallow import ValidationError
from flask import Blueprint, request
from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity,
)

from app.schemas.auth_schemas import (
    StudentRegisterSchema,
    CompanyRegisterSchema,
    LoginSchema,
    ChangePasswordSchema,
)
from app.services.auth_service import (
    register_student,
    register_company,
    login,
    refresh_access_token,
    change_password,
    get_profile,
    AuthError,
    EmailAlreadyExistsError,
    RollNumberAlreadyExistsError,
    InvalidCredentialsError,
    AccountInactiveError,
    RoleMismatchError,
    WrongPasswordError,
)
from app.utils.responses import (
    success_response,
    created_response,
    validation_error,
    bad_request,
    unauthorized,
    forbidden,
    conflict,
    not_found,
    server_error,
)

auth_bp = Blueprint("auth", __name__)

# Singleton schema instances (thread-safe, reused across requests)
_student_register_schema = StudentRegisterSchema()
_company_register_schema = CompanyRegisterSchema()
_login_schema = LoginSchema()
_change_password_schema = ChangePasswordSchema()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_json(schema):
    """
    Parse and validate the request JSON body with *schema*.

    Returns the cleaned data dict on success.
    Returns a 400/422 Flask response tuple on failure (routes must
    check `isinstance(result, tuple)` or use the pattern below).
    """
    json_body = request.get_json(silent=True)
    if json_body is None:
        return None, bad_request("Request body must be valid JSON with Content-Type: application/json.")
    try:
        data = schema.load(json_body)
        return data, None
    except ValidationError as exc:
        return None, validation_error(exc.messages)


def _handle_auth_error(exc: AuthError):
    """Map domain exceptions → HTTP responses."""
    if isinstance(exc, (EmailAlreadyExistsError, RollNumberAlreadyExistsError)):
        return conflict(str(exc))
    if isinstance(exc, InvalidCredentialsError):
        return unauthorized(str(exc))
    if isinstance(exc, (AccountInactiveError, RoleMismatchError)):
        return forbidden(str(exc))
    if isinstance(exc, WrongPasswordError):
        return unauthorized(str(exc))
    # Generic AuthError
    return bad_request(str(exc))


# ---------------------------------------------------------------------------
# Student Registration
# POST /api/auth/register/student
# ---------------------------------------------------------------------------

@auth_bp.post("/register/student")
def register_student_route():
    """
    Register a new student account.

    Body (JSON):
        email, password, first_name, last_name, roll_number,
        department, degree, batch_year
        [optional] phone, specialization, cgpa

    Returns 201 with access_token, refresh_token, user, student profile.
    """
    data, err = _load_json(_student_register_schema)
    if err:
        return err

    try:
        result = register_student(data)
    except AuthError as exc:
        return _handle_auth_error(exc)
    except Exception:
        return server_error()

    return created_response(
        data=result,
        message="Student account created successfully.",
    )


# ---------------------------------------------------------------------------
# Company Registration
# POST /api/auth/register/company
# ---------------------------------------------------------------------------

@auth_bp.post("/register/company")
def register_company_route():
    """
    Register a new company / recruiter account.

    Body (JSON):
        email, password, first_name, last_name, company_name
        [optional] phone, industry, website, description,
                   headquarters, hr_name, hr_email, hr_phone

    Returns 201 with access_token, refresh_token, user, company profile.
    Note: company starts as unverified; admin approval required to post jobs.
    """
    data, err = _load_json(_company_register_schema)
    if err:
        return err

    try:
        result = register_company(data)
    except AuthError as exc:
        return _handle_auth_error(exc)
    except Exception:
        return server_error()

    return created_response(
        data=result,
        message=(
            "Company account created successfully. "
            "Await admin verification before posting jobs."
        ),
    )


# ---------------------------------------------------------------------------
# General Login  (student + company + admin all use this)
# POST /api/auth/login
# ---------------------------------------------------------------------------

@auth_bp.post("/login")
def login_route():
    """
    Authenticate any user by email + password.

    Body (JSON):
        email, password

    Returns 200 with access_token, refresh_token, user dict.
    """
    data, err = _load_json(_login_schema)
    if err:
        return err

    try:
        result = login(data)
    except AuthError as exc:
        return _handle_auth_error(exc)
    except Exception:
        return server_error()

    return success_response(
        data=result,
        message="Login successful.",
    )


# ---------------------------------------------------------------------------
# Admin-only Login
# POST /api/auth/login/admin
# ---------------------------------------------------------------------------

@auth_bp.post("/login/admin")
def login_admin_route():
    """
    Authenticate admin users only.

    Body (JSON):
        email, password

    Returns 403 if the account's role is not 'admin'.
    """
    data, err = _load_json(_login_schema)
    if err:
        return err

    try:
        result = login(data, expected_role="admin")
    except AuthError as exc:
        return _handle_auth_error(exc)
    except Exception:
        return server_error()

    return success_response(
        data=result,
        message="Admin login successful.",
    )


# ---------------------------------------------------------------------------
# Refresh Access Token
# POST /api/auth/refresh
# ---------------------------------------------------------------------------

@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh_route():
    """
    Issue a new access token using a valid refresh token.

    Authorization: Bearer <refresh_token>

    Returns 200 with a new access_token.
    """
    user_id = int(get_jwt_identity())

    try:
        result = refresh_access_token(user_id)
    except AuthError as exc:
        return _handle_auth_error(exc)
    except Exception:
        return server_error()

    return success_response(
        data=result,
        message="Access token refreshed.",
    )


# ---------------------------------------------------------------------------
# Logout
# POST /api/auth/logout
# ---------------------------------------------------------------------------

@auth_bp.post("/logout")
@jwt_required()
def logout_route():
    """
    Logout the current user.

    In a stateless JWT setup, logout is client-side (discard both tokens).
    Production enhancement: add token to a server-side blocklist using
    Flask-JWT-Extended's token blocklist feature and a Redis/DB store.

    Authorization: Bearer <access_token>

    Returns 200 with a logout confirmation.
    """
    # TODO: add JWT jti to a blocklist (Redis / DB) for true server-side
    #       revocation when the feature is needed.
    return success_response(message="Logged out successfully. Please discard your tokens.")


# ---------------------------------------------------------------------------
# Change Password
# POST /api/auth/change-password
# ---------------------------------------------------------------------------

@auth_bp.post("/change-password")
@jwt_required()
def change_password_route():
    """
    Change the authenticated user's password.

    Authorization: Bearer <access_token>

    Body (JSON):
        current_password, new_password, confirm_password
    """
    data, err = _load_json(_change_password_schema)
    if err:
        return err

    user_id = int(get_jwt_identity())

    try:
        change_password(
            user_id=user_id,
            current_password=data["current_password"],
            new_password=data["new_password"],
        )
    except AuthError as exc:
        return _handle_auth_error(exc)
    except Exception:
        return server_error()

    return success_response(message="Password changed successfully.")


# ---------------------------------------------------------------------------
# Get Current User Profile
# GET /api/auth/me
# ---------------------------------------------------------------------------

@auth_bp.get("/me")
@jwt_required()
def me_route():
    """
    Return the full profile of the currently authenticated user.

    Authorization: Bearer <access_token>

    Returns user dict + role-specific profile (student or company).
    """
    user_id = int(get_jwt_identity())

    try:
        result = get_profile(user_id)
    except AuthError as exc:
        if exc.status_code == 404:
            return not_found("User")
        return _handle_auth_error(exc)
    except Exception:
        return server_error()

    return success_response(data=result)
