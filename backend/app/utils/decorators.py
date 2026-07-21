"""
Authorization decorators and JWT identity helpers.

Usage in route handlers:

    from flask_jwt_extended import jwt_required
    from app.utils.decorators import roles_required, get_current_user

    @bp.get("/admin/dashboard")
    @jwt_required()
    @roles_required("admin")
    def admin_dashboard():
        user = get_current_user()
        ...

    # Multiple allowed roles:
    @roles_required("admin", "company")
    def company_or_admin():
        ...
"""

import functools

from flask import g
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from app.utils.responses import forbidden, unauthorized


# ---------------------------------------------------------------------------
# Identity helpers
# ---------------------------------------------------------------------------

def get_current_user_id() -> int:
    """Return the integer user id from the current JWT."""
    return int(get_jwt_identity())


def get_current_user():
    """
    Return the User ORM object for the current JWT identity.

    Caches on Flask's `g` so repeated calls within a request hit the DB
    only once.
    """
    if hasattr(g, "_current_user"):
        return g._current_user

    from app.models.user import User
    user = User.query.get(get_current_user_id())
    g._current_user = user
    return user


def get_current_claims() -> dict:
    """Return the full JWT claims dict for the current request."""
    return get_jwt()


# ---------------------------------------------------------------------------
# Role-based access decorator
# ---------------------------------------------------------------------------

def roles_required(*allowed_roles: str):
    """
    Decorator factory that restricts a route to users whose role is in
    *allowed_roles*.

    Must be applied **after** @jwt_required() so the token is already
    verified when this decorator runs.

    Example::

        @bp.get("/admin-only")
        @jwt_required()
        @roles_required("admin")
        @roles_required("admin")
        def admin_only():
            ...
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            role = claims.get("role", "")
            if role not in allowed_roles:
                return forbidden(
                    f"Role '{role}' is not permitted to access this resource. "
                    f"Required: {list(allowed_roles)}."
                )
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# ---------------------------------------------------------------------------
# Active account guard
# ---------------------------------------------------------------------------

def active_required(fn):
    """
    Decorator that returns 403 if the JWT owner's account is deactivated.

    Must be applied after @jwt_required().
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None or not user.is_active:
            return forbidden("Your account has been deactivated.")
        return fn(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# Verified account guard
# ---------------------------------------------------------------------------

def verified_required(fn):
    """
    Decorator that returns 403 if the JWT owner has not verified their
    email address yet.

    Must be applied after @jwt_required().
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None or not user.is_verified:
            return forbidden("Please verify your email address before accessing this resource.")
        return fn(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# Convenience combos
# ---------------------------------------------------------------------------

def admin_required(fn):
    """Shorthand: jwt_required + roles_required('admin') + active_required."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception:
            return unauthorized()
        claims = get_jwt()
        if claims.get("role") != "admin":
            return forbidden("Admin access required.")
        user = get_current_user()
        if user is None or not user.is_active:
            return forbidden("Your account has been deactivated.")
        return fn(*args, **kwargs)
    return wrapper


def student_required(fn):
    """Shorthand: jwt_required + roles_required('student') + active_required."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception:
            return unauthorized()
        claims = get_jwt()
        if claims.get("role") != "student":
            return forbidden("Student access required.")
        user = get_current_user()
        if user is None or not user.is_active:
            return forbidden("Your account has been deactivated.")
        return fn(*args, **kwargs)
    return wrapper


def company_required(fn):
    """Shorthand: jwt_required + roles_required('company') + active_required."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception:
            return unauthorized()
        claims = get_jwt()
        if claims.get("role") != "company":
            return forbidden("Company access required.")
        user = get_current_user()
        if user is None or not user.is_active:
            return forbidden("Your account has been deactivated.")
        return fn(*args, **kwargs)
    return wrapper
