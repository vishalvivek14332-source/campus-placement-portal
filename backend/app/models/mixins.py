"""
Shared SQLAlchemy mixin classes.

Mixins are plain Python classes (no db.Model inheritance) that contribute
columns / methods to concrete model classes via Python's MRO.

Usage:
    class MyModel(TimestampMixin, SoftDeleteMixin, db.Model):
        ...
"""

from datetime import datetime, timezone

from app.extensions import db


def _utcnow():
    """Return the current UTC datetime (timezone-aware)."""
    return datetime.now(timezone.utc)


class TimestampMixin:
    """
    Adds created_at and updated_at columns that are managed automatically.

    - created_at  : set on INSERT, never changed.
    - updated_at  : set on INSERT, updated on every UPDATE via the
                    SQLAlchemy 'onupdate' hook.
    """

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        onupdate=_utcnow,
    )


class SoftDeleteMixin:
    """
    Adds a deleted_at column for soft-delete support.

    A NULL value means the row is active; a non-NULL datetime means it
    has been logically deleted without removing the row from the database.

    Actual query filtering (excluding soft-deleted rows) should be done at
    the service / query layer, not here.
    """

    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True, default=None)

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    def soft_delete(self):
        self.deleted_at = _utcnow()
