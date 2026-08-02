"""
Interview service layer.

Business logic for scheduling and retrieving interview rounds against an
existing Application. Routes call these functions and catch the domain
exceptions defined here.

Rules enforced:
  - Only the company that owns the job (via Application → Job → Company)
    may schedule an interview for that application — admins bypass this.
  - student_id / job_id are never taken from client input; they are
    always derived from the Application itself, so an interview can
    never be attached to the wrong student or job.
  - Application must not already be in a terminal REJECTED or SELECTED
    state — no further interview rounds make sense once the pipeline
    has concluded.
  - scheduled_at (already combined from interview_date + interview_time
    by the schema layer) must be in the future.
  - No two non-cancelled interviews for the same application may overlap
    in time (duration_minutes-aware).
  - Multiple rounds are supported — round_number simply increments the
    pipeline; nothing here caps it.
  - On successful scheduling, Application.transition_to() moves the
    application to INTERVIEW_SCHEDULED using the model's own state
    machine (timestamps + history record included).
  - update_interview(): only the owning company may edit; COMPLETED and
    CANCELLED interviews are frozen; a rescheduled scheduled_at is
    re-validated (future + no overlap, excluding itself) exactly like
    scheduling.
  - cancel_interview(): only the owning company may cancel; COMPLETED
    interviews cannot be cancelled; the row is never deleted, only
    marked CANCELLED with a stored reason. Application status is left
    untouched — cancelling one round doesn't imply the whole pipeline
    is rejected.
  - complete_interview(): only the owning company may complete; not
    allowed from COMPLETED or CANCELLED; only allowed once scheduled_at
    has passed; sets completed_at automatically.
  - record_feedback(): stores score/feedback/internal_notes/result on
    the interview, then drives the Application forward via
    Application.transition_to() (e.g. INTERVIEW_SCHEDULED → SELECTED /
    REJECTED) — the state machine, timestamps, and
    ApplicationStatusHistory record are never bypassed.
  - search_interviews(): reusable filter/sort/paginate engine mirroring
    the pattern used in application_service.py. Invalid/unknown filter
    values are ignored rather than raising, so callers always get a
    (possibly broader) result set instead of an error.

Public API
----------
schedule_interview(user_id, data) -> dict
get_interview(user_id, role, interview_id) -> dict
update_interview(user_id, interview_id, data) -> dict
cancel_interview(user_id, interview_id, reason) -> dict
complete_interview(user_id, interview_id) -> dict
record_feedback(user_id, interview_id, data) -> dict
search_interviews(**params) -> dict
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import or_, nulls_last

from app.extensions import db
from app.models.application import Application
from app.models.company import Company
from app.models.interview import Interview
from app.models.job import Job
from app.models.student import Student
from app.models.user import User
from app.models.enums import ApplicationStatus, InterviewStatus, InterviewMode


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------

class ApplicationNotFoundError(Exception):
    def __init__(self, application_id: int = None):
        msg = (
            f"Application with id={application_id} not found."
            if application_id else "Application not found."
        )
        super().__init__(msg)
        self.message = msg


class InterviewNotFoundError(Exception):
    def __init__(self, interview_id: int = None):
        msg = (
            f"Interview with id={interview_id} not found."
            if interview_id else "Interview not found."
        )
        super().__init__(msg)
        self.message = msg


class InterviewPermissionError(Exception):
    def __init__(self, message="You do not have permission to access this interview."):
        super().__init__(message)
        self.message = message


class CompanyNotFoundError(Exception):
    def __init__(self):
        super().__init__("Company profile not found for this account.")
        self.message = str(self)


class ApplicationRejectedError(Exception):
    def __init__(self):
        msg = "Cannot schedule an interview: this application has been rejected."
        super().__init__(msg)
        self.message = msg


class ApplicationAlreadySelectedError(Exception):
    def __init__(self):
        msg = "Cannot schedule an interview: this application has already been selected."
        super().__init__(msg)
        self.message = msg


class PastInterviewTimeError(Exception):
    def __init__(self):
        msg = "Interview date/time must be in the future."
        super().__init__(msg)
        self.message = msg


class OverlappingInterviewError(Exception):
    def __init__(self, existing_interview_id: int = None):
        msg = (
            f"This time slot overlaps with an existing interview "
            f"(id={existing_interview_id}) for this application."
            if existing_interview_id else
            "This time slot overlaps with an existing interview for this application."
        )
        super().__init__(msg)
        self.message = msg


class InvalidStatusTransitionError(Exception):
    def __init__(self, from_status: str, to_status: str):
        msg = f"Cannot transition application from '{from_status}' to '{to_status}'."
        super().__init__(msg)
        self.message = msg


class InterviewNotEditableError(Exception):
    def __init__(self, status: str = None):
        msg = (
            f"Interview cannot be modified in its current status ('{status}')."
            if status else "Interview cannot be modified in its current status."
        )
        super().__init__(msg)
        self.message = msg


class InterviewAlreadyCompletedError(Exception):
    def __init__(self):
        msg = "Cannot cancel an interview that has already been completed."
        super().__init__(msg)
        self.message = msg


class InterviewAlreadyCancelledError(Exception):
    def __init__(self):
        msg = "Cannot complete an interview that has been cancelled."
        super().__init__(msg)
        self.message = msg


class InterviewNotYetDueError(Exception):
    def __init__(self):
        msg = "Cannot complete an interview before its scheduled time has passed."
        super().__init__(msg)
        self.message = msg


class InvalidScoreError(Exception):
    def __init__(self):
        msg = "score must be between 0 and 10."
        super().__init__(msg)
        self.message = msg


# ---------------------------------------------------------------------------
# Internal helpers — ownership / lookups
# ---------------------------------------------------------------------------

# Application statuses that block scheduling any further interview round.
_TERMINAL_STATUSES = {
    ApplicationStatus.REJECTED,
    ApplicationStatus.SELECTED,
}

# Interview statuses that still "hold" a time slot and must be checked
# for overlap. A CANCELLED interview no longer occupies its slot.
_ACTIVE_INTERVIEW_STATUSES = {
    InterviewStatus.SCHEDULED,
    InterviewStatus.COMPLETED,
    InterviewStatus.NO_SHOW,
}

_DEFAULT_DURATION_MINUTES = 60


def _get_company_for_user(user_id: int) -> Company:
    company = Company.query.filter_by(user_id=user_id).first()
    if company is None or company.deleted_at is not None:
        raise CompanyNotFoundError()
    return company


def _get_application(application_id: int) -> Application:
    application = Application.query.get(application_id)
    if application is None:
        raise ApplicationNotFoundError(application_id)
    return application


def _get_interview(interview_id: int) -> Interview:
    interview = Interview.query.get(interview_id)
    if interview is None:
        raise InterviewNotFoundError(interview_id)
    return interview


def _assert_company_owns_application(user_id: int, application: Application) -> None:
    """
    Raise InterviewPermissionError unless the company owning *user_id*
    also owns the job that *application* was submitted to.
    """
    company = _get_company_for_user(user_id)
    job = Job.query.get(application.job_id)
    if job is None or job.company_id != company.id:
        raise InterviewPermissionError()


def _assert_company_owns_interview(user_id: int, interview: Interview) -> Company:
    """
    Raise InterviewPermissionError unless the company owning *user_id*
    also owns the job *interview* belongs to. Returns the company on
    success (callers that need it can reuse it instead of re-querying).
    """
    company = _get_company_for_user(user_id)
    job = Job.query.get(interview.job_id)
    if job is None or job.company_id != company.id:
        raise InterviewPermissionError()
    return company


def _assert_can_view_interview(user_id: int, role: str, interview: Interview) -> None:
    """
    Raise InterviewPermissionError unless *user_id*/*role* is permitted
    to view *interview*.

    - admin    : always allowed
    - student  : only their own interview
    - company  : only interviews for their own job postings
    """
    if role == "admin":
        return

    if role == "student":
        from app.models.student import Student
        student = Student.query.filter_by(user_id=user_id).first()
        if student is None or interview.student_id != student.id:
            raise InterviewPermissionError()
        return

    if role == "company":
        company = Company.query.filter_by(user_id=user_id).first()
        job = Job.query.get(interview.job_id)
        if company is None or job is None or job.company_id != company.id:
            raise InterviewPermissionError()
        return

    raise InterviewPermissionError()


def _assert_application_not_terminal(application: Application) -> None:
    if application.status == ApplicationStatus.REJECTED:
        raise ApplicationRejectedError()
    if application.status == ApplicationStatus.SELECTED:
        raise ApplicationAlreadySelectedError()


def _assert_not_completed_or_cancelled(interview: Interview) -> None:
    """
    Raise InterviewNotEditableError if *interview* is already COMPLETED
    or CANCELLED — both are frozen, terminal states for editing.
    """
    if interview.status in (InterviewStatus.COMPLETED, InterviewStatus.CANCELLED):
        raise InterviewNotEditableError(interview.status.value)


def _assert_future(scheduled_at: datetime) -> None:
    if scheduled_at.tzinfo is None:
        scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)
    if scheduled_at <= datetime.now(timezone.utc):
        raise PastInterviewTimeError()


def _assert_no_overlap(
    application_id: int,
    scheduled_at: datetime,
    duration_minutes: int,
    exclude_interview_id: int = None,
) -> None:
    """
    Raise OverlappingInterviewError if any active (non-cancelled)
    interview already scheduled for *application_id* overlaps the
    [scheduled_at, scheduled_at + duration_minutes) window.

    *exclude_interview_id* lets an update on an existing row skip
    comparing itself against its own current schedule.
    """
    new_start = scheduled_at
    if new_start.tzinfo is None:
        new_start = new_start.replace(tzinfo=timezone.utc)
    new_end = new_start + timedelta(minutes=duration_minutes or _DEFAULT_DURATION_MINUTES)

    query = Interview.query.filter(
        Interview.application_id == application_id,
        Interview.status.in_(_ACTIVE_INTERVIEW_STATUSES),
    )
    if exclude_interview_id is not None:
        query = query.filter(Interview.id != exclude_interview_id)
    existing_interviews = query.all()

    for existing in existing_interviews:
        existing_start = existing.scheduled_at
        if existing_start is None:
            continue
        if existing_start.tzinfo is None:
            existing_start = existing_start.replace(tzinfo=timezone.utc)
        existing_end = existing_start + timedelta(
            minutes=existing.duration_minutes or _DEFAULT_DURATION_MINUTES
        )

        # Standard interval-overlap check: two ranges overlap unless one
        # ends at/before the other starts.
        if new_start < existing_end and existing_start < new_end:
            raise OverlappingInterviewError(existing.id)


# ---------------------------------------------------------------------------
# Schedule Interview
# ---------------------------------------------------------------------------

def schedule_interview(user_id: int, data: dict) -> dict:
    """
    Schedule a new interview round for data["application_id"].

    student_id and job_id are always derived from the application row
    itself — never taken from client input — so the interview can never
    be attached to the wrong student or job.

    Validation order:
      1. Application exists.
      2. Caller's company owns the job the application was submitted to.
      3. Application is not REJECTED / SELECTED (terminal states).
      4. scheduled_at is in the future.
      5. scheduled_at does not overlap an existing active interview for
         the same application.

    On success:
      - Interview row is created (round_number defaults to 1 when not
        supplied, supporting multiple rounds per application).
      - Application.transition_to(INTERVIEW_SCHEDULED) is invoked via
        the model's own state machine, recording the status history.

    Raises:
        ApplicationNotFoundError
        CompanyNotFoundError
        InterviewPermissionError
        ApplicationRejectedError
        ApplicationAlreadySelectedError
        PastInterviewTimeError
        OverlappingInterviewError
        InvalidStatusTransitionError
    """
    application = _get_application(data["application_id"])
    _assert_company_owns_application(user_id, application)
    _assert_application_not_terminal(application)

    scheduled_at = data["scheduled_at"]
    duration_minutes = data.get("duration_minutes") or _DEFAULT_DURATION_MINUTES

    _assert_future(scheduled_at)
    _assert_no_overlap(application.id, scheduled_at, duration_minutes)

    interview = Interview(
        application_id=application.id,
        student_id=application.student_id,
        job_id=application.job_id,
        interviewer_id=data.get("interviewer_id"),
        round_number=data.get("round_number") or 1,
        round_name=data.get("round_name"),
        mode=data["mode"],
        status=InterviewStatus.SCHEDULED,
        scheduled_at=scheduled_at,
        duration_minutes=duration_minutes,
        meeting_link=data.get("meeting_link"),
        venue=data.get("venue"),
    )
    db.session.add(interview)

    # Application only needs to move to INTERVIEW_SCHEDULED the first
    # time a round is booked — transition_to() already no-ops/raises
    # appropriately for statuses that can't reach it, so guard on the
    # current status to avoid a spurious history entry on later rounds.
    if application.status != ApplicationStatus.INTERVIEW_SCHEDULED:
        try:
            application.transition_to(
                ApplicationStatus.INTERVIEW_SCHEDULED,
                changed_by_id=user_id,
                notes=f"Interview round {interview.round_number} scheduled.",
            )
        except ValueError:
            raise InvalidStatusTransitionError(
                application.status.value,
                ApplicationStatus.INTERVIEW_SCHEDULED.value,
            )

    db.session.commit()

    return interview.to_dict()


# ---------------------------------------------------------------------------
# Get Single Interview
# ---------------------------------------------------------------------------

def get_interview(user_id: int, role: str, interview_id: int) -> dict:
    """
    Return a single interview by ID, enforcing view permissions:
      - student can view only their own
      - company can view only interviews for their own job postings
      - admin can view any

    Raises:
        InterviewNotFoundError
        InterviewPermissionError
    """
    interview = _get_interview(interview_id)
    _assert_can_view_interview(user_id, role, interview)
    return interview.to_dict()


# ---------------------------------------------------------------------------
# Update Interview
# ---------------------------------------------------------------------------

# Fields update_interview() is allowed to touch. Anything else in *data*
# is silently ignored — application_id / student_id / job_id / status
# are never mutated here (status changes go through schedule/cancel/
# complete, which own the state machine).
_UPDATABLE_FIELDS = (
    "scheduled_at",
    "duration_minutes",
    "meeting_link",
    "venue",
    "mode",
    "round_name",
    "interviewer_id",
)


def update_interview(user_id: int, interview_id: int, data: dict) -> dict:
    """
    Apply a partial update to an existing, still-editable interview.

    Only the company owning the parent job may update. COMPLETED and
    CANCELLED interviews are frozen and cannot be edited.

    If scheduled_at is part of *data*, it is re-validated exactly like
    scheduling a new interview: must be in the future and must not
    overlap another active interview for the same application (the
    interview being updated is excluded from that overlap check against
    itself). duration_minutes, if supplied alongside or instead of
    scheduled_at, is taken into account for that same overlap check.

    Only keys present in _UPDATABLE_FIELDS are applied; anything else in
    *data* is ignored.

    Raises:
        InterviewNotFoundError
        InterviewPermissionError
        InterviewNotEditableError   — interview is COMPLETED or CANCELLED
        PastInterviewTimeError
        OverlappingInterviewError
    """
    interview = _get_interview(interview_id)
    _assert_company_owns_interview(user_id, interview)
    _assert_not_completed_or_cancelled(interview)

    # Resolve the effective scheduled_at / duration for the overlap +
    # future check — either the incoming value or, if not part of this
    # update, the interview's current value.
    new_scheduled_at = data.get("scheduled_at", interview.scheduled_at)
    new_duration = data.get("duration_minutes", interview.duration_minutes)

    reschedule_requested = "scheduled_at" in data
    if reschedule_requested:
        _assert_future(new_scheduled_at)

    if reschedule_requested or "duration_minutes" in data:
        _assert_no_overlap(
            interview.application_id,
            new_scheduled_at,
            new_duration,
            exclude_interview_id=interview.id,
        )

    for field in _UPDATABLE_FIELDS:
        if field in data:
            setattr(interview, field, data[field])

    db.session.commit()

    return interview.to_dict()


# ---------------------------------------------------------------------------
# Cancel Interview
# ---------------------------------------------------------------------------

def cancel_interview(user_id: int, interview_id: int, reason: str = None) -> dict:
    """
    Cancel an existing interview round.

    Only the company owning the parent job may cancel. A COMPLETED
    interview cannot be cancelled. The row is never deleted — status is
    set to CANCELLED and *reason* is stored in cancelled_reason,
    preserving the audit trail.

    Application status is deliberately left untouched: cancelling one
    round does not imply the whole application should be rejected —
    that remains a separate, explicit decision via the application
    service.

    Raises:
        InterviewNotFoundError
        InterviewPermissionError
        InterviewAlreadyCompletedError
    """
    interview = _get_interview(interview_id)
    _assert_company_owns_interview(user_id, interview)

    if interview.status == InterviewStatus.COMPLETED:
        raise InterviewAlreadyCompletedError()

    interview.status = InterviewStatus.CANCELLED
    interview.cancelled_reason = reason

    db.session.commit()

    return interview.to_dict()


# ---------------------------------------------------------------------------
# Complete Interview
# ---------------------------------------------------------------------------

def complete_interview(user_id: int, interview_id: int) -> dict:
    """
    Mark an interview round as COMPLETED.

    Only the company owning the parent job may complete. Not allowed
    while the interview is already COMPLETED or is CANCELLED. Only
    allowed once the scheduled interview time has actually passed —
    an interview can't be marked complete ahead of schedule.

    completed_at is set automatically to the current UTC time.
    Supports multiple rounds: completing one round has no effect on any
    other Interview row for the same application — round progression /
    application status changes are handled separately by
    record_feedback().

    Raises:
        InterviewNotFoundError
        InterviewPermissionError
        InterviewAlreadyCompletedError
        InterviewAlreadyCancelledError
        InterviewNotYetDueError
    """
    interview = _get_interview(interview_id)
    _assert_company_owns_interview(user_id, interview)

    if interview.status == InterviewStatus.COMPLETED:
        raise InterviewAlreadyCompletedError()
    if interview.status == InterviewStatus.CANCELLED:
        raise InterviewAlreadyCancelledError()

    scheduled_at = interview.scheduled_at
    if scheduled_at.tzinfo is None:
        scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if now < scheduled_at:
        raise InterviewNotYetDueError()

    interview.status = InterviewStatus.COMPLETED
    interview.completed_at = now

    db.session.commit()

    return interview.to_dict()


# ---------------------------------------------------------------------------
# Record Feedback
# ---------------------------------------------------------------------------

def record_feedback(user_id: int, interview_id: int, data: dict) -> dict:
    """
    Record interviewer feedback/outcome on an interview and, when a new
    Application status is supplied, drive the parent Application
    forward through its existing state machine.

    Stores on the Interview row (only keys present in *data* are
    applied):
      - score            (validated against the model's 0-10 range)
      - feedback
      - internal_notes
      - result

    If data["application_status"] is supplied, Application.transition_to()
    is invoked to move the application (e.g. INTERVIEW_SCHEDULED ->
    SELECTED / REJECTED). The state machine itself decides whether that
    transition is legal — it is never bypassed, and
    ApplicationStatusHistory is created automatically by transition_to().

    Only the company owning the parent job may record feedback.

    Raises:
        InterviewNotFoundError
        InterviewPermissionError
        ApplicationNotFoundError
        InvalidScoreError
        InvalidStatusTransitionError
    """
    interview = _get_interview(interview_id)
    _assert_company_owns_interview(user_id, interview)

    if "score" in data and data["score"] is not None:
        score = data["score"]
        if score < 0 or score > 10:
            raise InvalidScoreError()
        interview.score = score

    if "feedback" in data:
        interview.feedback = data["feedback"]
    if "internal_notes" in data:
        interview.internal_notes = data["internal_notes"]
    if "result" in data:
        interview.result = data["result"]

    application_status = data.get("application_status")
    if application_status is not None:
        application = _get_application(interview.application_id)
        new_status = ApplicationStatus(application_status)
        try:
            application.transition_to(
                new_status,
                changed_by_id=user_id,
                notes=data.get("reviewer_notes")
                or f"Recorded via interview round {interview.round_number} feedback.",
            )
        except ValueError:
            raise InvalidStatusTransitionError(
                application.status.value,
                new_status.value,
            )

    db.session.commit()

    return interview.to_dict()


# ---------------------------------------------------------------------------
# Search — reusable query-building helpers
# ---------------------------------------------------------------------------

def _build_interview_search_query():
    """
    Base query joining Interview -> Job -> Company and
    Interview -> Student -> User, so every filter/sort key below can be
    used without per-call joins.

    Uses inner joins since student_id/job_id are non-nullable foreign
    keys on Interview — every row always has a matching Student, User,
    Job, and Company.
    """
    return (
        Interview.query
        .join(Job, Interview.job_id == Job.id)
        .join(Company, Job.company_id == Company.id)
        .join(Student, Interview.student_id == Student.id)
        .join(User, Student.user_id == User.id)
    )


def _coerce_interview_status(value: Optional[str]) -> Optional[InterviewStatus]:
    """Return None for missing/invalid status strings instead of raising."""
    if not value:
        return None
    try:
        return InterviewStatus(value)
    except ValueError:
        return None


def _coerce_interview_mode(value: Optional[str]) -> Optional[InterviewMode]:
    """Return None for missing/invalid mode strings instead of raising."""
    if not value:
        return None
    try:
        return InterviewMode(value)
    except ValueError:
        return None


def _filter_by_student_name(query, student_name: Optional[str]):
    """Search by student name — matches User.first_name OR last_name."""
    if not student_name:
        return query
    term = f"%{student_name}%"
    return query.filter(or_(User.first_name.ilike(term), User.last_name.ilike(term)))


def _filter_by_company_name(query, company_name: Optional[str]):
    """Search by company name — matches Company.name."""
    if not company_name:
        return query
    return query.filter(Company.name.ilike(f"%{company_name}%"))


def _filter_by_job_title(query, job_title: Optional[str]):
    """Search by job title — matches Job.title."""
    if not job_title:
        return query
    return query.filter(Job.title.ilike(f"%{job_title}%"))


def _filter_by_interview_status(query, status_value: Optional[str]):
    """Search by interview status. Invalid values are ignored."""
    status = _coerce_interview_status(status_value)
    if status is None:
        return query
    return query.filter(Interview.status == status)


def _filter_by_interview_mode(query, mode_value: Optional[str]):
    """Search by interview mode. Invalid values are ignored."""
    mode = _coerce_interview_mode(mode_value)
    if mode is None:
        return query
    return query.filter(Interview.mode == mode)


def _filter_by_round_number(query, round_number: Optional[int]):
    """Search by interview round number."""
    if round_number is None:
        return query
    return query.filter(Interview.round_number == round_number)


def _filter_by_interviewer(query, interviewer_id: Optional[int]):
    """Search by interviewer (User) id."""
    if interviewer_id is None:
        return query
    return query.filter(Interview.interviewer_id == interviewer_id)


def _filter_by_date_range(
    query,
    scheduled_after: Optional[datetime],
    scheduled_before: Optional[datetime],
):
    """Date range filter on Interview.scheduled_at."""
    if scheduled_after is not None:
        query = query.filter(Interview.scheduled_at > scheduled_after)
    if scheduled_before is not None:
        query = query.filter(Interview.scheduled_at < scheduled_before)
    return query


def _filter_upcoming_interviews(query):
    """
    Restrict *query* to interviews still ahead of us: SCHEDULED status
    and scheduled_at in the future.
    """
    now = datetime.now(timezone.utc)
    return query.filter(
        Interview.status == InterviewStatus.SCHEDULED,
        Interview.scheduled_at > now,
    )


def _filter_completed_interviews(query):
    """Restrict *query* to interviews already marked COMPLETED."""
    return query.filter(Interview.status == InterviewStatus.COMPLETED)


def _apply_interview_search_filters(query, params: dict):
    """
    Apply all search / filter predicates to *query* from *params*.

    Params recognised
    ------------------
    student_id        int  — exact (Interview.student_id)
    company_id        int  — exact (Job.company_id)
    job_id            int  — exact (Interview.job_id)
    application_id    int  — exact (Interview.application_id)
    round_number      int  — exact
    interviewer_id    int  — exact
    interview_mode    str  — InterviewMode value (invalid -> skipped)
    interview_status  str  — InterviewStatus value (invalid -> skipped)
    student_name      str  — matches User.first_name OR last_name (ILIKE)
    company_name      str  — matches Company.name (ILIKE)
    job_title         str  — matches Job.title (ILIKE)
    search            str  — broad free-text: student name OR company
                              name OR job title
    scheduled_after    datetime — Interview.scheduled_at >
    scheduled_before   datetime — Interview.scheduled_at <
    view              str  — "upcoming" or "completed" convenience shortcut

    Unknown / None / invalid values are silently skipped — no exception
    raised for bad filters; callers get a normal (possibly broader)
    result set.
    """
    if params.get("student_id") is not None:
        query = query.filter(Interview.student_id == params["student_id"])
    if params.get("company_id") is not None:
        query = query.filter(Company.id == params["company_id"])
    if params.get("job_id") is not None:
        query = query.filter(Interview.job_id == params["job_id"])
    if params.get("application_id") is not None:
        query = query.filter(Interview.application_id == params["application_id"])

    query = _filter_by_round_number(query, params.get("round_number"))
    query = _filter_by_interviewer(query, params.get("interviewer_id"))
    query = _filter_by_interview_mode(query, params.get("interview_mode"))
    query = _filter_by_interview_status(query, params.get("interview_status"))

    query = _filter_by_student_name(query, params.get("student_name"))
    query = _filter_by_company_name(query, params.get("company_name"))
    query = _filter_by_job_title(query, params.get("job_title"))

    search = params.get("search")
    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                User.first_name.ilike(term),
                User.last_name.ilike(term),
                Company.name.ilike(term),
                Job.title.ilike(term),
            )
        )

    query = _filter_by_date_range(
        query, params.get("scheduled_after"), params.get("scheduled_before")
    )

    view = params.get("view")
    if view == "upcoming":
        query = _filter_upcoming_interviews(query)
    elif view == "completed":
        query = _filter_completed_interviews(query)

    return query


# Sort-option aliases. Maps user-facing string -> (column, direction).
# All four join targets (Job, Company, Student, User) are always present
# on the base query from _build_interview_search_query(), so every sort
# key here is safe to use regardless of which filters were supplied.
_INTERVIEW_SORT_MAP = {
    "newest":    (Interview.created_at, "desc"),
    "oldest":    (Interview.created_at, "asc"),
    "upcoming":  (Interview.scheduled_at, "asc"),
    "completed": (Interview.completed_at, "desc"),
}
_DEFAULT_INTERVIEW_SORT = "newest"


def _apply_interview_sort(query, sort_by: Optional[str], sort_order: Optional[str] = None):
    """
    Apply ORDER BY from *sort_by* (one of _INTERVIEW_SORT_MAP's keys).

    *sort_order* overrides the default direction when provided. Unknown
    sort_by values fall back to "newest". NULLs sort last so incomplete
    rows (e.g. completed_at is NULL for non-completed interviews) never
    bubble to the top.
    """
    col, default_dir = _INTERVIEW_SORT_MAP.get(
        sort_by or "", _INTERVIEW_SORT_MAP[_DEFAULT_INTERVIEW_SORT]
    )
    direction = sort_order if sort_order in ("asc", "desc") else default_dir

    order_expr = col.asc() if direction == "asc" else col.desc()
    try:
        order_expr = nulls_last(order_expr)
    except Exception:
        pass  # not supported on all backends (e.g. SQLite in tests)

    return query.order_by(order_expr)


def _paginate_interviews(
    query,
    page: int,
    per_page: int,
    include_student: bool = False,
    include_job: bool = False,
) -> dict:
    """
    Reusable pagination helper. Returns items / total / page / per_page
    / pages — the shared shape expected by every paginated response in
    this service.
    """
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return {
        "items": [
            i.to_dict(include_student=include_student, include_job=include_job)
            for i in items
        ],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    max(1, -(-total // per_page)),
    }


def _empty_interview_page(page: int, per_page: int) -> dict:
    return {"items": [], "total": 0, "page": page, "per_page": per_page, "pages": 1}


# ---------------------------------------------------------------------------
# Search Interviews  (public, reusable)
# ---------------------------------------------------------------------------

def search_interviews(**params) -> dict:
    """
    Reusable interview search/filter/sort/pagination entry point.

    Accepts any combination of the filter keys documented on
    _apply_interview_search_filters, plus:
      page       int  (default 1)
      per_page   int  (default 20)
      sort_by    str  — "newest" | "oldest" | "upcoming" | "completed"
      sort_order str  — "asc" | "desc" (overrides sort_by's default dir)

    Invalid/unknown filter values are ignored rather than raising, so
    callers always get a (possibly broader) result set instead of an
    error. Route-level permission scoping (e.g. restricting a company
    caller to their own company_id, or a student caller to their own
    student_id) is the caller's responsibility — this function performs
    no authorization checks of its own.

    Returns:
        dict with items / total / page / per_page / pages.
    """
    page = max(1, params.get("page") or 1)
    per_page = params.get("per_page") or 20
    per_page = max(1, min(per_page, 100))

    query = _build_interview_search_query()
    query = _apply_interview_search_filters(query, params)
    query = _apply_interview_sort(query, params.get("sort_by"), params.get("sort_order"))

    return _paginate_interviews(
        query,
        page,
        per_page,
        include_student=bool(params.get("include_student")),
        include_job=bool(params.get("include_job")),
    )
