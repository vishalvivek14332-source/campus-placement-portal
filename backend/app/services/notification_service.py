"""
Notification service layer.

Business logic for retrieving, searching, marking-read, and deleting
Notification rows. Routes call these functions and catch the domain
exceptions defined here.

Rules enforced:
  - get_notification(): a user may only fetch their own notification;
    an admin may fetch any.
  - get_user_notifications(): always scoped to the caller's own
    user_id; supports unread_only and notification_type filters plus
    pagination/sorting via the shared search engine.
  - search_notifications(): admin-only, unrestricted, full filter set
    (including cross-user search by name/type/read-status/date-range).
  - mark_as_read(): a user may only mark their own notification;
    idempotent — marking an already-read notification again is a no-op
    that still returns the current (already-read) row rather than
    raising.
  - mark_all_as_read(): bulk-updates every unread notification owned
    by the caller and returns the number of rows updated.
  - delete_notification(): a user may only delete their own
    notification; an admin may delete any. Deletion is permanent (hard
    delete — Notification has no soft-delete column).

Public API
----------
get_notification(user_id, role, notification_id) -> dict
get_user_notifications(user_id, **params) -> dict
search_notifications(**params) -> dict
mark_as_read(user_id, notification_id) -> dict
mark_all_as_read(user_id) -> int
delete_notification(user_id, role, notification_id) -> None
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import or_, case

from app.extensions import db, socketio
from app.models.notification import Notification
from app.models.user import User
from app.models.enums import NotificationType


def create_notification(
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "general",
    reference_id: Optional[int] = None,
    reference_type: Optional[str] = None,
) -> dict:
    """
    Create a new notification, persist it to the database, and emit a live WebSocket event.
    """
    ntype = _coerce_notification_type(notification_type) or NotificationType.GENERAL
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        type=ntype,
        reference_id=reference_id,
        reference_type=reference_type,
    )
    db.session.add(notification)
    db.session.commit()

    notification_dict = notification.to_dict()
    try:
        socketio.emit("new_notification", notification_dict, room=f"user_{user_id}")
    except Exception:
        pass  # Graceful fallback if socket context is inactive

    return notification_dict


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------

class NotificationNotFoundError(Exception):
    def __init__(self, notification_id: int = None):
        msg = (
            f"Notification with id={notification_id} not found."
            if notification_id else "Notification not found."
        )
        super().__init__(msg)
        self.message = msg


class NotificationPermissionError(Exception):
    def __init__(self, message="You do not have permission to access this notification."):
        super().__init__(message)
        self.message = message


# ---------------------------------------------------------------------------
# Internal helpers — lookups / ownership
# ---------------------------------------------------------------------------

def _get_notification(notification_id: int) -> Notification:
    notification = Notification.query.get(notification_id)
    if notification is None:
        raise NotificationNotFoundError(notification_id)
    return notification


def _assert_owner_or_admin(user_id: int, role: str, notification: Notification) -> None:
    """
    Raise NotificationPermissionError unless *user_id* owns
    *notification*, or *role* is "admin".
    """
    if role == "admin":
        return
    if notification.user_id != user_id:
        raise NotificationPermissionError()


# ---------------------------------------------------------------------------
# Search — reusable query-building helpers
# ---------------------------------------------------------------------------

def _build_notification_search_query():
    """
    Base query joining Notification -> User, so name-based search and
    any user-scoped filter can be used without a per-call join.

    Inner join is safe: user_id is a non-nullable foreign key on
    Notification, so every row always has a matching User.
    """
    return Notification.query.join(User, Notification.user_id == User.id)


def _coerce_notification_type(value: Optional[str]) -> Optional[NotificationType]:
    """Return None for missing/invalid type strings instead of raising."""
    if not value:
        return None
    try:
        return NotificationType(value)
    except ValueError:
        return None


def _filter_by_notification_type(query, type_value: Optional[str]):
    """Filter by NotificationType. Invalid values are ignored."""
    ntype = _coerce_notification_type(type_value)
    if ntype is None:
        return query
    return query.filter(Notification.type == ntype)


def _filter_by_read_status(query, is_read: Optional[bool]):
    """Filter by read/unread state. None means "no filter"."""
    if is_read is None:
        return query
    return query.filter(Notification.is_read == is_read)


def _filter_by_user_id(query, user_id: Optional[int]):
    if user_id is None:
        return query
    return query.filter(Notification.user_id == user_id)


def _filter_by_reference(query, reference_id: Optional[int], reference_type: Optional[str]):
    if reference_id is not None:
        query = query.filter(Notification.reference_id == reference_id)
    if reference_type:
        query = query.filter(Notification.reference_type == reference_type)
    return query


def _filter_by_user_name(query, user_name: Optional[str]):
    """Search by recipient name — matches User.first_name OR last_name."""
    if not user_name:
        return query
    term = f"%{user_name}%"
    return query.filter(or_(User.first_name.ilike(term), User.last_name.ilike(term)))


def _filter_by_title(query, title: Optional[str]):
    if not title:
        return query
    return query.filter(Notification.title.ilike(f"%{title}%"))


def _filter_by_message(query, message: Optional[str]):
    if not message:
        return query
    return query.filter(Notification.message.ilike(f"%{message}%"))


def _filter_by_date_range(
    query,
    created_after: Optional[datetime],
    created_before: Optional[datetime],
):
    """Date range filter on Notification.created_at."""
    if created_after is not None:
        query = query.filter(Notification.created_at > created_after)
    if created_before is not None:
        query = query.filter(Notification.created_at < created_before)
    return query


def _apply_notification_search_filters(query, params: dict):
    """
    Apply all search / filter predicates to *query* from *params*.

    Params recognised
    ------------------
    notification_type   str  — NotificationType value (invalid -> skipped)
    is_read              bool — exact
    user_id               int  — exact
    reference_id          int  — exact
    reference_type        str  — exact
    user_name             str  — matches User.first_name OR last_name (ILIKE)
    notification_title    str  — matches Notification.title (ILIKE)
    notification_message  str  — matches Notification.message (ILIKE)
    search                str  — broad free-text: title OR message OR
                                  recipient name
    created_after          datetime — Notification.created_at >
    created_before         datetime — Notification.created_at <

    Unknown / None / invalid values are silently skipped — no exception
    raised for bad filters; callers get a normal (possibly broader)
    result set.
    """
    query = _filter_by_notification_type(query, params.get("notification_type"))
    query = _filter_by_read_status(query, params.get("is_read"))
    query = _filter_by_user_id(query, params.get("user_id"))
    query = _filter_by_reference(query, params.get("reference_id"), params.get("reference_type"))

    query = _filter_by_user_name(query, params.get("user_name"))
    query = _filter_by_title(query, params.get("notification_title"))
    query = _filter_by_message(query, params.get("notification_message"))

    search = params.get("search")
    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Notification.title.ilike(term),
                Notification.message.ilike(term),
                User.first_name.ilike(term),
                User.last_name.ilike(term),
            )
        )

    query = _filter_by_date_range(
        query, params.get("created_after"), params.get("created_before")
    )

    return query


# Sort-option aliases. "unread_first" pushes unread rows to the top,
# newest-first within each read-state group.
_DEFAULT_SORT = "newest"


def _apply_notification_sort(query, sort_by: Optional[str]):
    """
    Apply ORDER BY from *sort_by*: "newest" | "oldest" | "unread_first".
    Unknown values fall back to "newest".
    """
    if sort_by == "oldest":
        return query.order_by(Notification.created_at.asc())
    if sort_by == "unread_first":
        # is_read False (0) sorts before True (1) with a plain ascending
        # order; an explicit CASE keeps the intent readable regardless
        # of how the backend represents booleans.
        return query.order_by(
            case((Notification.is_read.is_(False), 0), else_=1).asc(),
            Notification.created_at.desc(),
        )
    # "newest" and any unrecognised value.
    return query.order_by(Notification.created_at.desc())


def _paginate_notifications(query, page: int, per_page: int) -> dict:
    """
    Reusable pagination helper. Returns items / total / page / per_page
    / pages — the shared shape expected by every paginated response in
    this service.
    """
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return {
        "items":    [n.to_dict() for n in items],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    max(1, -(-total // per_page)),
    }


def _run_notification_search(params: dict) -> dict:
    """
    Shared engine behind get_user_notifications() and
    search_notifications(): build -> filter -> sort -> paginate.
    Never performs authorization — callers are responsible for scoping
    (e.g. forcing params["user_id"]) before calling this.
    """
    page = max(1, params.get("page") or 1)
    per_page = params.get("per_page") or 20
    per_page = max(1, min(per_page, 100))

    query = _build_notification_search_query()
    query = _apply_notification_search_filters(query, params)
    query = _apply_notification_sort(query, params.get("sort_by") or _DEFAULT_SORT)

    return _paginate_notifications(query, page, per_page)


# ---------------------------------------------------------------------------
# Get Single Notification
# ---------------------------------------------------------------------------

def get_notification(user_id: int, role: str, notification_id: int) -> dict:
    """
    Return a single notification by ID.

    A user may only access their own notification; an admin may access
    any.

    Raises:
        NotificationNotFoundError
        NotificationPermissionError
    """
    notification = _get_notification(notification_id)
    _assert_owner_or_admin(user_id, role, notification)
    return notification.to_dict()


# ---------------------------------------------------------------------------
# Get User Notifications  (self-scoped)
# ---------------------------------------------------------------------------

def get_user_notifications(user_id: int, **params) -> dict:
    """
    Return a paginated list of the caller's own notifications.

    Accepts:
      unread_only          bool — shortcut for is_read=False
      notification_type    str  — NotificationType value
      page / per_page       int
      sort_by                str  — "newest" | "oldest" | "unread_first"

    Always scoped to *user_id* — no other caller's notifications are
    ever returned, regardless of what params contains.
    """
    scoped_params = dict(params)
    scoped_params["user_id"] = user_id

    if scoped_params.pop("unread_only", False):
        scoped_params["is_read"] = False

    return _run_notification_search(scoped_params)


# ---------------------------------------------------------------------------
# Search Notifications  (admin only, public/reusable)
# ---------------------------------------------------------------------------

def search_notifications(**params) -> dict:
    """
    Reusable, unrestricted notification search/filter/sort/pagination
    entry point — intended for admin use.

    Accepts any combination of the filter keys documented on
    _apply_notification_search_filters, plus page / per_page / sort_by.
    Invalid/unknown filter values are ignored rather than raising, so
    callers always get a (possibly broader) result set instead of an
    error.

    Performs no authorization of its own — restricting this to admins
    is the caller's (route's) responsibility.

    Returns:
        dict with items / total / page / per_page / pages.
    """
    return _run_notification_search(dict(params))


# ---------------------------------------------------------------------------
# Mark As Read
# ---------------------------------------------------------------------------

def mark_as_read(user_id: int, notification_id: int) -> dict:
    """
    Mark a single notification as read.

    A user may only mark their own notification. Idempotent: calling
    this twice on an already-read notification is a safe no-op that
    still returns the current row (mark_as_read() on the model itself
    is a no-op once is_read is already True).

    Raises:
        NotificationNotFoundError
        NotificationPermissionError
    """
    notification = _get_notification(notification_id)
    if notification.user_id != user_id:
        raise NotificationPermissionError()

    notification.mark_as_read()
    db.session.commit()

    return notification.to_dict()


# ---------------------------------------------------------------------------
# Mark All As Read
# ---------------------------------------------------------------------------

def mark_all_as_read(user_id: int) -> int:
    """
    Mark every unread notification belonging to *user_id* as read.

    Returns the number of rows updated (0 if the user had none unread).
    """
    now = datetime.now(timezone.utc)

    unread = Notification.query.filter_by(user_id=user_id, is_read=False).all()
    count = len(unread)

    for notification in unread:
        notification.is_read = True
        notification.read_at = now

    db.session.commit()

    return count


# ---------------------------------------------------------------------------
# Delete Notification
# ---------------------------------------------------------------------------

def delete_notification(user_id: int, role: str, notification_id: int) -> None:
    """
    Permanently delete a notification.

    A user may only delete their own notification; an admin may delete
    any. Notification has no soft-delete column, so this is a hard
    delete.

    Raises:
        NotificationNotFoundError
        NotificationPermissionError
    """
    notification = _get_notification(notification_id)
    _assert_owner_or_admin(user_id, role, notification)

    db.session.delete(notification)
    db.session.commit()
