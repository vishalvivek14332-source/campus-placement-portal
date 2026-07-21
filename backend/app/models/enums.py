"""
Application-wide enumerations.

All enums are Python stdlib `enum.Enum` subclasses so they can be used
both by SQLAlchemy (via `db.Enum(MyEnum)`) and by Marshmallow schemas /
any other layer that needs the same value set.

Keeping them in a single module avoids circular imports and gives a
single source of truth for every status / role in the system.
"""

import enum


# ---------------------------------------------------------------------------
# User / Auth
# ---------------------------------------------------------------------------

class UserRole(str, enum.Enum):
    """Roles that can be assigned to a User account."""

    STUDENT = "student"
    COMPANY = "company"
    ADMIN = "admin"


# ---------------------------------------------------------------------------
# Job Posting
# ---------------------------------------------------------------------------

class JobType(str, enum.Enum):
    """Nature of the employment offer."""

    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    INTERNSHIP = "internship"
    CONTRACT = "contract"


class JobStatus(str, enum.Enum):
    """Publication lifecycle of a job posting."""

    DRAFT = "draft"
    OPEN = "open"
    CLOSED = "closed"
    CANCELLED = "cancelled"


# ---------------------------------------------------------------------------
# Application Lifecycle
# ---------------------------------------------------------------------------

class ApplicationStatus(str, enum.Enum):
    """
    Ordered lifecycle stages of a placement application.

    Allowed state transitions (enforced at the service layer):

        APPLIED → UNDER_REVIEW → SHORTLISTED → INTERVIEW_SCHEDULED
                                                      ↓           ↓
                                                 SELECTED     REJECTED
        Any stage → REJECTED  (withdraw / outright rejection)
    """

    APPLIED = "applied"
    UNDER_REVIEW = "under_review"
    SHORTLISTED = "shortlisted"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    SELECTED = "selected"
    REJECTED = "rejected"


# ---------------------------------------------------------------------------
# Interview
# ---------------------------------------------------------------------------

class InterviewMode(str, enum.Enum):
    """How the interview will be conducted."""

    ONLINE = "online"
    IN_PERSON = "in_person"
    HYBRID = "hybrid"


class InterviewStatus(str, enum.Enum):
    """Outcome / progress of a scheduled interview."""

    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


# ---------------------------------------------------------------------------
# Notification
# ---------------------------------------------------------------------------

class NotificationType(str, enum.Enum):
    """Category of notification sent to users."""

    APPLICATION_UPDATE = "application_update"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    JOB_POSTED = "job_posted"
    SHORTLISTED = "shortlisted"
    OFFER_LETTER = "offer_letter"
    GENERAL = "general"
