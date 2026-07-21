"""
Database models package.

All model classes are imported here so that:
  1. Flask-Migrate (Alembic) can discover every table when generating
     migration scripts.
  2. SQLAlchemy's relationship resolution works correctly — all mapped
     classes must be imported before the mapper registry is used.
  3. Application code can do `from app.models import User, Student, ...`
     without needing to know which sub-module each lives in.

Import order matters where there are forward references: base/mixin
modules first, then concrete models in dependency order.
"""

# --- Shared helpers (no db.Model subclasses, safe to import first) ---
from app.models.mixins import TimestampMixin, SoftDeleteMixin   # noqa: F401
from app.models.enums import (                                   # noqa: F401
    UserRole,
    JobType,
    JobStatus,
    ApplicationStatus,
    InterviewMode,
    InterviewStatus,
    NotificationType,
)

# --- Concrete models (order: parent before child) ---
from app.models.user import User                                 # noqa: F401
from app.models.student import Student                           # noqa: F401
from app.models.company import Company                           # noqa: F401
from app.models.job import Job                                   # noqa: F401
from app.models.application import Application, ApplicationStatusHistory  # noqa: F401
from app.models.interview import Interview                       # noqa: F401
from app.models.notification import Notification                 # noqa: F401

__all__ = [
    # Mixins
    "TimestampMixin",
    "SoftDeleteMixin",
    # Enums
    "UserRole",
    "JobType",
    "JobStatus",
    "ApplicationStatus",
    "InterviewMode",
    "InterviewStatus",
    "NotificationType",
    # Models
    "User",
    "Student",
    "Company",
    "Job",
    "Application",
    "ApplicationStatusHistory",
    "Interview",
    "Notification",
]
