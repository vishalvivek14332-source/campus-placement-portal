"""
Notification Blueprint  —  /api/notifications/*

Role enforcement
----------------
GET    /notifications/                    any authenticated user (own notifications)
GET    /notifications/<id>                any authenticated user (owner or admin — checked in service)
PATCH  /notifications/<id>/read           any authenticated user (owner only — checked in service)
PATCH  /notifications/read-all            any authenticated user (own notifications)
DELETE /notifications/<id>                any authenticated user (owner or admin — checked in service)
GET    /notifications/admin/notifications admin only (unified advanced search across all users)

Controllers stay thin: validate with Marshmallow, call exactly one
notification_service function, translate the result/exception into a
standard JSON envelope. All business logic lives in
notification_service.py.
"""

from marshmallow import ValidationError
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app.schemas.notification_schemas import (
    UpdateNotificationSchema,
    SearchNotificationSchema,
)
from app.services.notification_service import (
    get_notification,
    get_user_notifications,
    search_notifications,
    mark_as_read,
    mark_all_as_read,
    delete_notification,
    NotificationNotFoundError,
    NotificationPermissionError,
)
from app.utils.decorators import admin_required
from app.utils.responses import (
    success_response,
    validation_error,
    not_found,
    forbidden,
    server_error,
)

notification_bp = Blueprint("notifications", __name__)

_update_schema = UpdateNotificationSchema()
_search_schema = SearchNotificationSchema()


# ---------------------------------------------------------------------------
# Identity / body-parsing helpers
# ---------------------------------------------------------------------------

def _uid() -> int:
    return int(get_jwt_identity())


def _role() -> str:
    return get_jwt().get("role", "")


def _load_args(schema):
    try:
        return schema.load(request.args), None
    except ValidationError as exc:
        return None, validation_error(exc.messages)


def _map_search_params(loaded: dict) -> dict:
    """
    Translate SearchNotificationSchema's field name ("type") to the
    name notification_service.search_notifications /
    get_user_notifications expect ("notification_type").
    """
    params = dict(loaded)
    params["notification_type"] = params.pop("type", None)
    return params


def _truthy(value) -> bool:
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _handle_service_error(exc: Exception):
    if isinstance(exc, NotificationNotFoundError):
        return not_found(exc.message)
    if isinstance(exc, NotificationPermissionError):
        return forbidden(exc.message)
    return server_error()


# ---------------------------------------------------------------------------
# GET /api/notifications/   —   list current user's notifications
# ---------------------------------------------------------------------------

@notification_bp.get("/")
@jwt_required()
def list_notifications_route():
    """List the current user's own notifications (paginated, filterable)."""
    params, err = _load_args(_search_schema)
    if err:
        return err

    params = _map_search_params(params)

    # unread_only is a convenience shortcut supported by the service but
    # not modelled as its own SearchNotificationSchema field — read it
    # straight off the query string.
    if _truthy(request.args.get("unread_only", "")):
        params["unread_only"] = True

    try:
        result = get_user_notifications(_uid(), **params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/notifications/<id>   —   notification details
# ---------------------------------------------------------------------------

@notification_bp.get("/<int:notification_id>")
@jwt_required()
def get_notification_route(notification_id: int):
    """Get a single notification (owner or admin — checked in service)."""
    try:
        result = get_notification(_uid(), _role(), notification_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# PATCH /api/notifications/<id>/read   —   mark as read
# ---------------------------------------------------------------------------

@notification_bp.patch("/<int:notification_id>/read")
@jwt_required()
def mark_as_read_route(notification_id: int):
    """Mark a single notification as read. Idempotent — safe to call twice."""
    try:
        result = mark_as_read(_uid(), notification_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Notification marked as read.")


# ---------------------------------------------------------------------------
# PATCH /api/notifications/read-all   —   mark all as read
# ---------------------------------------------------------------------------

@notification_bp.patch("/read-all")
@jwt_required()
def mark_all_as_read_route():
    """Mark every unread notification belonging to the current user as read."""
    try:
        updated_count = mark_all_as_read(_uid())
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(
        data={"updated_count": updated_count},
        message=f"{updated_count} notification(s) marked as read.",
    )


# ---------------------------------------------------------------------------
# DELETE /api/notifications/<id>   —   delete notification
# ---------------------------------------------------------------------------

@notification_bp.delete("/<int:notification_id>")
@jwt_required()
def delete_notification_route(notification_id: int):
    """Permanently delete a notification (owner or admin — checked in service)."""
    try:
        delete_notification(_uid(), _role(), notification_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(message="Notification deleted successfully.")


# ---------------------------------------------------------------------------
# GET /api/notifications/admin/notifications   —   admin advanced search
# ---------------------------------------------------------------------------

@notification_bp.get("/admin/notifications")
@jwt_required()
@admin_required
def admin_search_notifications_route():
    """Unified advanced search across every user's notifications (Admin only)."""
    params, err = _load_args(_search_schema)
    if err:
        return err

    params = _map_search_params(params)

    try:
        result = search_notifications(**params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)
