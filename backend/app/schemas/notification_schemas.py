"""
Marshmallow schemas for the Notification module.

Schemas
-------
NotificationResponseSchema   single notification dump (outbound)
NotificationListSchema       paginated list dump (outbound)
UpdateNotificationSchema     PATCH /api/notifications/:id  (mark as read /
                              mark all as read)
SearchNotificationSchema     GET   /api/notifications/     (query params)

Field coverage
--------------
id, user_id, type, title, message, reference_id, reference_type,
metadata, is_read, read_at, created_at, updated_at, mark_all, page,
per_page, sort_by, type / is_read filters, date range (created_after /
created_before).
"""

from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    ValidationError,
    pre_load,
    EXCLUDE,
)

from app.models.enums import NotificationType

# ---------------------------------------------------------------------------
# Constants — reuse existing enum as single source of truth
# ---------------------------------------------------------------------------

_TYPE_VALUES = [t.value for t in NotificationType]

_SORT_VALUES = ["newest", "oldest"]
_DEFAULT_SORT = "newest"


def _strip_all(data: dict) -> dict:
    if not isinstance(data, dict):
        return data
    return {
        k: (v.strip() if v.strip() != "" else None) if isinstance(v, str) else v
        for k, v in data.items()
    }


# ---------------------------------------------------------------------------
# 1. UpdateNotificationSchema  —  PATCH /api/notifications/:id
# ---------------------------------------------------------------------------

class UpdateNotificationSchema(Schema):
    """
    Validates a request to mark a single notification as read, or to
    mark every notification for the caller as read in one call.

    is_read       bool  — set the read state explicitly (defaults to
                           True; a client that just wants to "mark as
                           read" can send an empty body).
    mark_all      bool  — when true, applies to every notification
                           belonging to the caller instead of a single
                           id. Mutually exclusive with a per-id PATCH
                           body carrying is_read=False (there is no
                           bulk "mark all unread" use case).
    """

    class Meta:
        unknown = EXCLUDE

    is_read = fields.Bool(load_default=True)
    mark_all = fields.Bool(load_default=False)

    @pre_load
    def strip_strings(self, data, **kwargs):
        return _strip_all(data)

    @validates_schema
    def mark_all_requires_read_true(self, data, **kwargs):
        if data.get("mark_all") and not data.get("is_read", True):
            raise ValidationError(
                {"mark_all": ["mark_all can only be used to mark notifications as read."]}
            )


# ---------------------------------------------------------------------------
# 2. Pagination  (inlined — reused by the search schema)
# ---------------------------------------------------------------------------

class _PaginationMixin(Schema):
    """Shared pagination fields — page & per_page."""

    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))


# ---------------------------------------------------------------------------
# 3. SearchNotificationSchema  —  GET /api/notifications/  (query params)
# ---------------------------------------------------------------------------

class SearchNotificationSchema(_PaginationMixin):
    """
    Query-string parameters for listing / filtering a user's
    notifications.

    Unknown query keys are silently ignored.
    """

    class Meta:
        unknown = EXCLUDE

    # ---- Filters ----
    type = fields.Str(
        load_default=None,
        validate=validate.OneOf(
            _TYPE_VALUES,
            error=f"type must be one of: {', '.join(_TYPE_VALUES)}.",
        ),
    )
    is_read = fields.Bool(load_default=None)

    reference_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    reference_type = fields.Str(
        load_default=None,
        validate=validate.Length(max=50, error="reference_type cannot exceed 50 characters."),
    )

    # ---- Free text (title / message) ----
    search = fields.Str(
        load_default=None,
        validate=validate.Length(max=200, error="search query too long (max 200 chars)."),
    )

    # ---- Date range on created_at ----
    created_after = fields.DateTime(load_default=None, format="iso")
    created_before = fields.DateTime(load_default=None, format="iso")

    # ---- Sorting ----
    sort_by = fields.Str(
        load_default=_DEFAULT_SORT,
        validate=validate.OneOf(
            _SORT_VALUES,
            error=f"sort_by must be one of: {', '.join(_SORT_VALUES)}.",
        ),
    )

    @pre_load
    def strip_strings(self, data, **kwargs):
        return _strip_all(data)

    @validates_schema
    def date_range_valid(self, data, **kwargs):
        after = data.get("created_after")
        before = data.get("created_before")
        if after and before and after > before:
            raise ValidationError(
                {"created_before": ["created_before must be after created_after."]}
            )


# ---------------------------------------------------------------------------
# 4. NotificationResponseSchema  —  single notification dump
# ---------------------------------------------------------------------------

class NotificationResponseSchema(Schema):
    """
    Full serialisation of a Notification ORM object for API responses.
    Dump-only — never used for loading.
    """

    id = fields.Int(dump_default=None)
    user_id = fields.Int()

    type = fields.Str()
    title = fields.Str()
    message = fields.Str()

    reference_id = fields.Int(allow_none=True)
    reference_type = fields.Str(allow_none=True)
    metadata = fields.Dict(keys=fields.Str(), values=fields.Raw(), allow_none=True)

    is_read = fields.Bool()
    read_at = fields.DateTime(allow_none=True, format="iso")

    created_at = fields.DateTime(format="iso")
    updated_at = fields.DateTime(format="iso")


# ---------------------------------------------------------------------------
# 5. NotificationListSchema  —  paginated list dump
# ---------------------------------------------------------------------------

class NotificationListSchema(Schema):
    """
    Wraps a list of NotificationResponseSchema objects with pagination
    metadata. Used as the shape of GET /api/notifications/ responses.
    """

    items = fields.List(fields.Nested(NotificationResponseSchema))
    total = fields.Int()
    page = fields.Int()
    per_page = fields.Int()
    pages = fields.Int()

    # Unread count within the current filter scope — useful for a
    # frontend notification-bell badge without a second request.
    unread_count = fields.Int(dump_default=0)

    # Applied filter echo-back (useful for frontend state)
    filters = fields.Dict(keys=fields.Str(), values=fields.Raw(), dump_default={})
