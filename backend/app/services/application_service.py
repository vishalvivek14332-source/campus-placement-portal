"""
Application service layer.

Business logic for the student → job application lifecycle. Routes call
these functions and catch the domain exceptions defined here.

Rules enforced:
  - A student may apply to a given job only once (DB UniqueConstraint
    backs this up; service checks first for a clean error message).
  - Job must be OPEN, not soft-deleted.
  - Applications are blocked once application_deadline has passed.
  - Student must satisfy Job.is_student_eligible() (CGPA, backlogs,
    batch, department, degree).
  - Withdrawal is only allowed from early-stage statuses (APPLIED,
    UNDER_REVIEW) — once shortlisted/interviewing, withdrawal must go
    through REJECTED via the standard status transition, not a silent
    delete, to preserve the audit trail.
  - Status changes reuse Application.transition_to(), which already
    implements the full state machine + timestamps + history record.

Public API
----------
apply_for_job(user_id, data)                    → dict
withdraw_application(user_id, application_id)    → dict
get_application(user_id, role, application_id)   → dict
get_student_applications(user_id, **kw)          → dict
get_company_applicants(user_id, **kw)            → dict
update_application_status(user_id, application_id, data) → dict
search_applications(**kw)                        → dict   ← advanced search (new, admin/cross-cutting)
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import or_, nulls_last

from app.extensions import db
from app.models.application import Application, ApplicationStatusHistory
from app.models.student import Student
from app.models.company import Company
from app.models.job import Job
from app.models.user import User
from app.models.enums import ApplicationStatus, JobStatus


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


class ApplicationPermissionError(Exception):
    def __init__(self, message="You do not have permission to access this application."):
        super().__init__(message)
        self.message = message


class DuplicateApplicationError(Exception):
    def __init__(self):
        msg = "You have already applied to this job."
        super().__init__(msg)
        self.message = msg


class JobNotFoundError(Exception):
    def __init__(self, job_id: int = None):
        msg = f"Job with id={job_id} not found." if job_id else "Job not found."
        super().__init__(msg)
        self.message = msg


class JobNotOpenError(Exception):
    def __init__(self, status: str = None):
        msg = (
            f"This job is not accepting applications (status: {status})."
            if status else "This job is not accepting applications."
        )
        super().__init__(msg)
        self.message = msg


class ApplicationDeadlinePassedError(Exception):
    def __init__(self):
        msg = "The application deadline for this job has passed."
        super().__init__(msg)
        self.message = msg


class StudentNotEligibleError(Exception):
    def __init__(self, reasons: list[str]):
        msg = "You are not eligible for this job: " + " ".join(reasons)
        super().__init__(msg)
        self.message = msg
        self.reasons = reasons


class StudentNotFoundError(Exception):
    def __init__(self):
        super().__init__("Student profile not found for this account.")
        self.message = str(self)


class CompanyNotFoundError(Exception):
    def __init__(self):
        super().__init__("Company profile not found for this account.")
        self.message = str(self)


class InvalidStatusTransitionError(Exception):
    def __init__(self, from_status: str, to_status: str):
        msg = f"Cannot transition application from '{from_status}' to '{to_status}'."
        super().__init__(msg)
        self.message = msg


class WithdrawalNotAllowedError(Exception):
    def __init__(self, status: str):
        msg = (
            f"Applications in '{status}' stage can no longer be withdrawn. "
            "Contact the placement cell if you need to opt out."
        )
        super().__init__(msg)
        self.message = msg


# ---------------------------------------------------------------------------
# Internal helpers — ownership / lookups
# ---------------------------------------------------------------------------

# Statuses from which a student may self-withdraw. Once the process has
# progressed to interview stage or beyond, withdrawal must be handled as
# a REJECTED transition by the company/admin to preserve a clean audit
# trail (a student "un-applying" mid-interview is a business event, not
# a delete).
_WITHDRAWABLE_STATUSES = {
    ApplicationStatus.APPLIED,
    ApplicationStatus.UNDER_REVIEW,
}


def _get_student_for_user(user_id: int) -> Student:
    student = Student.query.filter_by(user_id=user_id).first()
    if student is None:
        raise StudentNotFoundError()
    return student


def _get_company_for_user(user_id: int) -> Company:
    company = Company.query.filter_by(user_id=user_id).first()
    if company is None or company.deleted_at is not None:
        raise CompanyNotFoundError()
    return company


def _get_open_job(job_id: int) -> Job:
    """
    Return the Job for *job_id*, enforcing it exists, is not deleted,
    and is currently OPEN.

    Raises JobNotFoundError / JobNotOpenError as appropriate.
    """
    job = Job.query.filter(
        Job.id == job_id,
        Job.deleted_at.is_(None),
    ).first()
    if job is None:
        raise JobNotFoundError(job_id)
    if job.status != JobStatus.OPEN:
        raise JobNotOpenError(job.status.value)
    return job


def _get_application(application_id: int) -> Application:
    application = Application.query.get(application_id)
    if application is None:
        raise ApplicationNotFoundError(application_id)
    return application


def _assert_can_view_application(user_id: int, role: str, application: Application) -> None:
    """
    Raise ApplicationPermissionError unless *user_id*/*role* is permitted
    to view *application*.

    - admin           : always allowed
    - student         : only their own application
    - company         : only applications to their own job postings
    """
    if role == "admin":
        return

    if role == "student":
        student = Student.query.filter_by(user_id=user_id).first()
        if student is None or application.student_id != student.id:
            raise ApplicationPermissionError()
        return

    if role == "company":
        company = Company.query.filter_by(user_id=user_id).first()
        job = Job.query.get(application.job_id)
        if company is None or job is None or job.company_id != company.id:
            raise ApplicationPermissionError()
        return

    raise ApplicationPermissionError()


# ---------------------------------------------------------------------------
# Internal helpers — search / filter / sort / paginate  (shared engine)
# ---------------------------------------------------------------------------

def _coerce_status(value: Optional[str]) -> Optional[ApplicationStatus]:
    """Return None for missing/invalid status strings instead of raising."""
    if not value:
        return None
    try:
        return ApplicationStatus(value)
    except ValueError:
        return None


# Sort-option aliases. Maps user-facing string → (column, direction).
# "company" and "student" sort on joined columns, so the base query must
# already include those joins — _build_search_query always joins Job,
# Company, Application.student, Student.user so every sort key is safe
# to use regardless of which filters were supplied.
_SORT_MAP = {
    "newest":  (Application.created_at, "desc"),
    "oldest":  (Application.created_at, "asc"),
    "status":  (Application.status,     "asc"),
    "company": (Company.name,           "asc"),
    "student": (User.first_name,        "asc"),
    # raw column names (backward-compat)
    "created_at": (Application.created_at, "desc"),
    "updated_at": (Application.updated_at, "desc"),
}
_DEFAULT_SORT = "newest"


def _build_search_query():
    """
    Base query joining Application → Job → Company and
    Application → Student → User, so every filter/sort key in
    _apply_search_filters / _SORT_MAP can be used without per-call joins.

    Uses outer-join-safe inner joins since student_id/job_id are
    non-nullable foreign keys — every Application row always has a
    matching Job, Company, Student, and User.
    """
    return (
        Application.query
        .join(Job, Application.job_id == Job.id)
        .join(Company, Job.company_id == Company.id)
        .join(Student, Application.student_id == Student.id)
        .join(User, Student.user_id == User.id)
    )


def _apply_search_filters(query, params: dict):
    """
    Apply all search / filter predicates to *query* from *params*.

    Params recognised
    ------------------
    student_name    str  — matches User.first_name OR User.last_name (ILIKE)
    company_name    str  — matches Company.name (ILIKE)
    job_title       str  — matches Job.title (ILIKE)
    search          str  — matches student name OR company name OR job title
                            (broad free-text convenience filter)
    status          str  — ApplicationStatus value (invalid → skipped)
    department      str  — Student.department (ILIKE)
    batch_year      int  — Student.batch_year (exact)
    company_id      int  — exact
    job_id          int  — exact
    applied_after   datetime — Application.created_at >
    applied_before  datetime — Application.created_at <

    Unknown / None values are silently skipped — no exception raised for
    invalid filters; callers get a normal (possibly broader) result set.
    """
    # ---- Targeted name/title searches ----
    student_name = params.get("student_name")
    if student_name:
        term = f"%{student_name}%"
        query = query.filter(
            or_(User.first_name.ilike(term), User.last_name.ilike(term))
        )

    company_name = params.get("company_name")
    if company_name:
        query = query.filter(Company.name.ilike(f"%{company_name}%"))

    job_title = params.get("job_title")
    if job_title:
        query = query.filter(Job.title.ilike(f"%{job_title}%"))

    # ---- Broad free-text convenience filter ----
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

    # ---- Status ----
    status = _coerce_status(params.get("status"))
    if status is not None:
        query = query.filter(Application.status == status)

    # ---- Department ----
    department = params.get("department")
    if department:
        query = query.filter(Student.department.ilike(f"%{department}%"))

    # ---- Batch ----
    batch_year = params.get("batch_year")
    if batch_year is not None:
        query = query.filter(Student.batch_year == batch_year)

    # ---- Company / Job IDs ----
    company_id = params.get("company_id")
    if company_id is not None:
        query = query.filter(Company.id == company_id)

    job_id = params.get("job_id")
    if job_id is not None:
        query = query.filter(Application.job_id == job_id)

    # ---- Date range ----
    applied_after = params.get("applied_after")
    if applied_after is not None:
        query = query.filter(Application.created_at > applied_after)

    applied_before = params.get("applied_before")
    if applied_before is not None:
        query = query.filter(Application.created_at < applied_before)

    return query


def _apply_sort(query, sort_by: Optional[str], sort_order: Optional[str] = None):
    """
    Apply ORDER BY from *sort_by* (named alias or raw column name).

    *sort_order* overrides the default direction in _SORT_MAP when
    provided. Unknown sort_by values fall back to "newest". NULLs sort
    last so incomplete rows never bubble to the top.
    """
    col, default_dir = _SORT_MAP.get(sort_by or "", _SORT_MAP[_DEFAULT_SORT])
    direction = sort_order if sort_order in ("asc", "desc") else default_dir

    order_expr = col.asc() if direction == "asc" else col.desc()
    try:
        order_expr = nulls_last(order_expr)
    except Exception:
        pass  # not supported on all backends (e.g. SQLite in tests)

    return query.order_by(order_expr)


def _paginate(
    query,
    page: int,
    per_page: int,
    include_student: bool = False,
    include_job: bool = False,
) -> dict:
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return {
        "items": [
            a.to_dict(include_student=include_student, include_job=include_job)
            for a in items
        ],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    max(1, -(-total // per_page)),
    }


def _empty_page(page: int, per_page: int) -> dict:
    return {"items": [], "total": 0, "page": page, "per_page": per_page, "pages": 1}


# ---------------------------------------------------------------------------
# Apply for Job
# ---------------------------------------------------------------------------

def apply_for_job(user_id: int, data: dict) -> dict:
    """
    Submit a new application from the student owning *user_id* to the
    job identified by data["job_id"].

    Validation order:
      1. Student profile exists.
      2. Job exists, not deleted, and status == OPEN.
      3. Application deadline (if set) has not passed.
      4. Student has not already applied to this job.
      5. Student satisfies Job.is_student_eligible().

    On success, falls back to the student's on-file resume_url when
    data["resume_url"] is not supplied.

    Raises:
        StudentNotFoundError
        JobNotFoundError
        JobNotOpenError
        ApplicationDeadlinePassedError
        DuplicateApplicationError
        StudentNotEligibleError
    """
    student = _get_student_for_user(user_id)
    job = _get_open_job(data["job_id"])

    # ---- Deadline check ----
    if job.application_deadline is not None:
        deadline = job.application_deadline
        now = datetime.now(timezone.utc)
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if now > deadline:
            raise ApplicationDeadlinePassedError()

    # ---- Duplicate check ----
    existing = Application.query.filter_by(
        student_id=student.id, job_id=job.id
    ).first()
    if existing is not None:
        raise DuplicateApplicationError()

    # ---- Eligibility check (reuses Job.is_student_eligible) ----
    is_eligible, reasons = job.is_student_eligible(student)
    if not is_eligible:
        raise StudentNotEligibleError(reasons)

    # ---- Create application ----
    application = Application(
        student_id=student.id,
        job_id=job.id,
        status=ApplicationStatus.APPLIED,
        cover_letter=data.get("cover_letter"),
        resume_url=data.get("resume_url") or student.resume_url,
    )
    db.session.add(application)
    db.session.commit()

    return application.to_dict(include_student=False, include_job=True)


# ---------------------------------------------------------------------------
# Withdraw Application
# ---------------------------------------------------------------------------

def withdraw_application(user_id: int, application_id: int) -> dict:
    """
    Withdraw the caller's own application.

    Only allowed while status is APPLIED or UNDER_REVIEW. Implemented as
    a REJECTED transition (via the model's state machine) rather than a
    row delete, preserving the audit trail.

    Raises:
        ApplicationNotFoundError
        ApplicationPermissionError — not the owning student
        WithdrawalNotAllowedError  — too late to withdraw
    """
    student = _get_student_for_user(user_id)
    application = _get_application(application_id)

    if application.student_id != student.id:
        raise ApplicationPermissionError()

    if application.status not in _WITHDRAWABLE_STATUSES:
        raise WithdrawalNotAllowedError(application.status.value)

    application.transition_to(
        ApplicationStatus.REJECTED,
        changed_by_id=user_id,
        notes="Withdrawn by student.",
    )
    db.session.commit()

    return application.to_dict()


# ---------------------------------------------------------------------------
# Get Single Application
# ---------------------------------------------------------------------------

def get_application(user_id: int, role: str, application_id: int) -> dict:
    """
    Return a single application by ID, enforcing view permissions:
      - student can view only their own
      - company can view only applications to their own jobs
      - admin can view any

    Raises:
        ApplicationNotFoundError
        ApplicationPermissionError
    """
    application = _get_application(application_id)
    _assert_can_view_application(user_id, role, application)
    return application.to_dict(include_student=True, include_job=True)


# ---------------------------------------------------------------------------
# Get Student's Own Applications
# ---------------------------------------------------------------------------

def get_student_applications(
    user_id: int,
    status: Optional[str] = None,
    job_id: Optional[int] = None,
    company_name: Optional[str] = None,
    job_title: Optional[str] = None,
    search: Optional[str] = None,
    applied_after: Optional[datetime] = None,
    applied_before: Optional[datetime] = None,
    sort_by: str = "newest",
    sort_order: Optional[str] = None,
    page: int = 1,
    per_page: int = 20,
    **kwargs,
) -> dict:
    """
    Paginated list of applications submitted by the student owning
    *user_id*. Thin wrapper around the shared search engine, scoped to
    a single student.

    Raises:
        StudentNotFoundError
    """
    student = _get_student_for_user(user_id)

    query = _build_search_query().filter(Application.student_id == student.id)
    params = {
        "status": status, "job_id": job_id,
        "company_name": company_name, "job_title": job_title,
        "search": search,
        "applied_after": applied_after, "applied_before": applied_before,
    }
    query = _apply_search_filters(query, params)
    query = _apply_sort(query, sort_by, sort_order)

    return _paginate(query, page, per_page, include_student=False, include_job=True)


# ---------------------------------------------------------------------------
# Get Company's Applicants
# ---------------------------------------------------------------------------

def get_company_applicants(
    user_id: int,
    job_id: Optional[int] = None,
    status: Optional[str] = None,
    student_name: Optional[str] = None,
    department: Optional[str] = None,
    batch_year: Optional[int] = None,
    search: Optional[str] = None,
    applied_after: Optional[datetime] = None,
    applied_before: Optional[datetime] = None,
    sort_by: str = "newest",
    sort_order: Optional[str] = None,
    page: int = 1,
    per_page: int = 20,
    **kwargs,
) -> dict:
    """
    Paginated list of applications submitted to jobs owned by the
    company of *user_id*. Thin wrapper around the shared search engine,
    scoped to a single company.

    Optionally scoped to a single job_id (must belong to this company —
    silently returns an empty list rather than leaking other companies'
    job IDs).

    Raises:
        CompanyNotFoundError
    """
    company = _get_company_for_user(user_id)

    if job_id is not None:
        owns_job = Job.query.filter(
            Job.id == job_id,
            Job.company_id == company.id,
            Job.deleted_at.is_(None),
        ).first()
        if owns_job is None:
            return _empty_page(page, per_page)

    query = _build_search_query().filter(Company.id == company.id)
    params = {
        "status": status, "job_id": job_id,
        "student_name": student_name,
        "department": department, "batch_year": batch_year,
        "search": search,
        "applied_after": applied_after, "applied_before": applied_before,
    }
    query = _apply_search_filters(query, params)
    query = _apply_sort(query, sort_by, sort_order)

    return _paginate(query, page, per_page, include_student=True, include_job=False)


# ---------------------------------------------------------------------------
# search_applications  —  advanced unified search (new, cross-cutting / admin)
# ---------------------------------------------------------------------------

def search_applications(
    # ---- Text ----
    student_name: Optional[str] = None,
    company_name: Optional[str] = None,
    job_title: Optional[str] = None,
    search: Optional[str] = None,            # broad convenience filter
    # ---- Filters ----
    status: Optional[str] = None,
    department: Optional[str] = None,
    batch_year: Optional[int] = None,
    company_id: Optional[int] = None,
    job_id: Optional[int] = None,
    applied_after: Optional[datetime] = None,
    applied_before: Optional[datetime] = None,
    # ---- Sort ----
    sort_by: str = "newest",
    sort_order: Optional[str] = None,
    # ---- Pagination ----
    page: int = 1,
    per_page: int = 20,
    **kwargs,
) -> dict:
    """
    Unified advanced application search across the entire platform.
    Intended for admin / placement-cell views (no student or company
    scoping applied) — role/permission gating happens at the route layer.

    All filters are optional and composable; invalid/unknown values are
    skipped gracefully rather than raising.

    Sort aliases
    ------------
    newest   → created_at DESC  (default)
    oldest   → created_at ASC
    status   → status ASC
    company  → company name ASC
    student  → student first name ASC

    Raw column names (backward-compat): created_at, updated_at.
    """
    params = {
        "student_name":   student_name,
        "company_name":   company_name,
        "job_title":      job_title,
        "search":         search,
        "status":         status,
        "department":     department,
        "batch_year":     batch_year,
        "company_id":     company_id,
        "job_id":         job_id,
        "applied_after":  applied_after,
        "applied_before": applied_before,
    }

    query = _build_search_query()
    query = _apply_search_filters(query, params)
    query = _apply_sort(query, sort_by, sort_order)

    result = _paginate(query, page, per_page, include_student=True, include_job=True)

    # Echo applied filters back so the route / frontend can reflect state
    result["filters"] = {k: v for k, v in params.items() if v is not None}
    result["filters"]["sort_by"]    = sort_by
    result["filters"]["sort_order"] = sort_order

    return result


# ---------------------------------------------------------------------------
# Update Application Status
# ---------------------------------------------------------------------------

def update_application_status(user_id: int, application_id: int, data: dict) -> dict:
    """
    Transition an application's status. Only the owning company (via
    their job posting) or an admin may call this — role gating happens
    at the route layer; here we still verify company ownership when the
    caller has a company profile, as defence in depth.

    Reuses Application.transition_to() — the model's state machine —
    for the actual status change, timestamp bookkeeping, and history
    record creation.

    Offer fields (offer_ctc, offer_letter_url, joining_date) are applied
    directly on the model when present in *data*; the schema layer
    guarantees they only arrive alongside status == 'selected'.

    Raises:
        ApplicationNotFoundError
        ApplicationPermissionError — caller doesn't own the parent job
        InvalidStatusTransitionError
    """
    application = _get_application(application_id)

    company = Company.query.filter_by(user_id=user_id).first()
    if company is None or company.deleted_at is not None:
        raise ApplicationPermissionError()
    job = Job.query.get(application.job_id)
    if job is None or job.company_id != company.id:
        raise ApplicationPermissionError()

    new_status = ApplicationStatus(data["status"])

    try:
        application.transition_to(
            new_status,
            changed_by_id=user_id,
            notes=data.get("reviewer_notes"),
        )
    except ValueError:
        raise InvalidStatusTransitionError(application.status.value, new_status.value)

    # reviewer bookkeeping
    application.reviewed_by_id = user_id
    if data.get("reviewer_notes") is not None:
        application.reviewer_notes = data["reviewer_notes"]

    # offer details — only meaningful once status is SELECTED (schema-enforced)
    if data.get("offer_ctc") is not None:
        application.offer_ctc = data["offer_ctc"]
    if data.get("offer_letter_url") is not None:
        application.offer_letter_url = data["offer_letter_url"]
    if data.get("joining_date") is not None:
        application.joining_date = data["joining_date"]

    # mark the student placed once selected
    if new_status == ApplicationStatus.SELECTED and application.student:
        application.student.is_placed = True

    db.session.commit()

    return application.to_dict(include_student=True, include_job=True)
