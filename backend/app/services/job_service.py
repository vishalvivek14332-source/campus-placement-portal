"""
Job service layer.

Business logic for job posting lifecycle. Routes call these functions
and catch the domain exceptions defined here.

Rules enforced:
  - Only verified + active companies can create jobs.
  - Only the owning company (matched via user_id → company) can
    update or delete their jobs.
  - Soft-delete only — sets Job.deleted_at, never removes rows.
  - required_skills, eligible_batches, eligible_departments,
    eligible_degrees stored via their CSV property setters on the model.

Public API
----------
create_job(user_id, data)           → dict
update_job(user_id, job_id, data)   → dict
delete_job(user_id, job_id)         → dict
get_job(job_id, include_company)    → dict
get_company_jobs(user_id, **kw)     → dict
get_active_jobs(**kw)               → dict
search_jobs(**kw)                   → dict   ← advanced search (new)
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import or_, nulls_last

from app.extensions import db
from app.models.job import Job
from app.models.company import Company
from app.models.enums import JobType, JobStatus


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------

class JobNotFoundError(Exception):
    def __init__(self, job_id: int = None):
        msg = f"Job with id={job_id} not found." if job_id else "Job not found."
        super().__init__(msg)
        self.message = msg


class JobPermissionError(Exception):
    def __init__(self, message="You do not have permission to modify this job."):
        super().__init__(message)
        self.message = message


class CompanyNotVerifiedError(Exception):
    def __init__(self):
        msg = (
            "Your company account must be verified by an admin "
            "before you can post jobs."
        )
        super().__init__(msg)
        self.message = msg


class CompanyNotActiveError(Exception):
    def __init__(self):
        msg = "Your company account is deactivated. Contact admin."
        super().__init__(msg)
        self.message = msg


class CompanyNotFoundError(Exception):
    def __init__(self):
        super().__init__("Company profile not found for this account.")
        self.message = str(self)


class InvalidJobStatusTransitionError(Exception):
    def __init__(self, from_status: str, to_status: str):
        msg = f"Cannot transition job status from '{from_status}' to '{to_status}'."
        super().__init__(msg)
        self.message = msg


# ---------------------------------------------------------------------------
# Internal helpers — write
# ---------------------------------------------------------------------------

_VALID_STATUS_TRANSITIONS: dict[JobStatus, set] = {
    JobStatus.DRAFT:     {JobStatus.OPEN, JobStatus.CANCELLED},
    JobStatus.OPEN:      {JobStatus.CLOSED, JobStatus.CANCELLED},
    JobStatus.CLOSED:    {JobStatus.OPEN},
    JobStatus.CANCELLED: set(),
}


def _get_verified_company(user_id: int) -> Company:
    company = Company.query.filter_by(user_id=user_id).first()
    if company is None or company.deleted_at is not None:
        raise CompanyNotFoundError()
    if not company.is_active:
        raise CompanyNotActiveError()
    if not company.is_verified:
        raise CompanyNotVerifiedError()
    return company


def _get_own_job(user_id: int, job_id: int) -> tuple[Company, Job]:
    job = Job.query.filter(
        Job.id == job_id,
        Job.deleted_at.is_(None),
    ).first()
    if job is None:
        raise JobNotFoundError(job_id)

    company = Company.query.filter_by(user_id=user_id).first()
    if company is None or job.company_id != company.id:
        raise JobPermissionError()

    return company, job


def _apply_list_fields(job: Job, data: dict) -> None:
    if "eligible_batches" in data:
        job.eligible_batches_list = data["eligible_batches"]
    if "eligible_departments" in data:
        job.eligible_departments_list = data["eligible_departments"]
    if "eligible_degrees" in data:
        job.eligible_degrees_list = data["eligible_degrees"]
    if "required_skills" in data:
        job.required_skills_list = data["required_skills"]


_SCALAR_FIELDS = (
    "title", "description", "responsibilities", "requirements",
    "job_type", "status",
    "location", "is_remote",
    "ctc_min", "ctc_max", "stipend",
    "min_cgpa", "max_backlogs",
    "application_deadline", "expected_joining_date",
    "openings",
)


def _apply_scalar_fields(job: Job, data: dict) -> None:
    for field in _SCALAR_FIELDS:
        if field not in data:
            continue
        value = data[field]
        if field == "job_type" and isinstance(value, str):
            value = JobType(value)
        elif field == "status" and isinstance(value, str):
            value = JobStatus(value)
        setattr(job, field, value)


# ---------------------------------------------------------------------------
# Internal helpers — search / filter / sort
# ---------------------------------------------------------------------------

def _coerce_job_type(value: Optional[str]) -> Optional[JobType]:
    """Silently return None for unrecognised job_type strings."""
    if value is None:
        return None
    try:
        return JobType(value)
    except ValueError:
        return None


def _coerce_job_status(value: Optional[str]) -> Optional[JobStatus]:
    if value is None:
        return None
    try:
        return JobStatus(value)
    except ValueError:
        return None


# Sort-option aliases accepted by search_jobs / get_active_jobs
# Maps user-facing string → (column, direction)
_SORT_MAP = {
    # named aliases
    "newest":         (Job.created_at,           "desc"),
    "oldest":         (Job.created_at,           "asc"),
    "highest_salary": (Job.ctc_max,              "desc"),
    "lowest_salary":  (Job.ctc_min,              "asc"),
    "deadline":       (Job.application_deadline, "asc"),
    # raw column names (backward-compat with existing get_active_jobs callers)
    "created_at":           (Job.created_at,           "desc"),
    "application_deadline": (Job.application_deadline, "asc"),
    "ctc_min":              (Job.ctc_min,              "asc"),
    "ctc_max":              (Job.ctc_max,              "desc"),
    "title":                (Job.title,                "asc"),
}
_DEFAULT_SORT = ("newest", "desc")


def _build_base_query(open_only: bool = True):
    """
    Return a query base joining Job → Company.

    open_only=True  : restrict to OPEN jobs from verified+active companies
                      (student / public view).
    open_only=False : no status / company restriction (company / admin view).
    """
    q = Job.query.join(Job.company).filter(Job.deleted_at.is_(None))
    if open_only:
        q = q.filter(
            Job.status      == JobStatus.OPEN,
            Company.is_verified == True,   # noqa: E712
            Company.is_active   == True,   # noqa: E712
        )
    return q


def _apply_search_filters(query, params: dict):
    """
    Apply all search / filter predicates to *query* from *params*.

    Handles every filter accepted by both get_active_jobs and search_jobs.
    Unknown / None values are silently skipped — no exception raised for
    invalid enum strings (coerced to None, filter skipped).

    Params recognised
    -----------------
    search          str   — title OR company name OR description ILIKE
    title           str   — title ILIKE only
    company_name    str   — company name ILIKE
    company_id      int
    job_type        str   — JobType value (invalid → skipped)
    status          str   — JobStatus value (invalid → skipped)
    location        str   — ILIKE
    is_remote       bool
    department      str   — eligible_departments CSV ILIKE (or NULL = any)
    degree          str   — eligible_degrees CSV ILIKE (or NULL = any)
    batch_year      int   — eligible_batches CSV contains year (or NULL = any)
    min_cgpa        float — jobs whose min_cgpa ≤ value (student meets bar)
    salary_min      float — ctc_min OR stipend ≥ value
    salary_max      float — ctc_max OR stipend ≤ value
    ctc_min_gte     float — ctc_min ≥ value (legacy alias, kept for compat)
    ctc_max_lte     float — ctc_max ≤ value (legacy alias)
    deadline_after  datetime — application_deadline > value
    """
    # ---- Full-text: title + company name + description ----
    search = params.get("search")
    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Job.title.ilike(term),
                Job.description.ilike(term),
                Company.name.ilike(term),
            )
        )

    # ---- Title only ----
    title = params.get("title")
    if title:
        query = query.filter(Job.title.ilike(f"%{title}%"))

    # ---- Company name only ----
    company_name = params.get("company_name")
    if company_name:
        query = query.filter(Company.name.ilike(f"%{company_name}%"))

    # ---- Company ID ----
    company_id = params.get("company_id")
    if company_id:
        query = query.filter(Job.company_id == company_id)

    # ---- Job type ----
    job_type = _coerce_job_type(params.get("job_type"))
    if job_type is not None:
        query = query.filter(Job.job_type == job_type)

    # ---- Status (only meaningful for admin / company views) ----
    status = _coerce_job_status(params.get("status"))
    if status is not None:
        query = query.filter(Job.status == status)

    # ---- Location ----
    location = params.get("location")
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))

    # ---- Remote ----
    is_remote = params.get("is_remote")
    if is_remote is not None:
        query = query.filter(Job.is_remote == is_remote)

    # ---- Eligibility — department (CSV column or NULL = open to all) ----
    department = params.get("department")
    if department:
        query = query.filter(
            or_(
                Job.eligible_departments.is_(None),
                Job.eligible_departments == "",
                Job.eligible_departments.ilike(f"%{department}%"),
            )
        )

    # ---- Eligibility — degree ----
    degree = params.get("degree")
    if degree:
        query = query.filter(
            or_(
                Job.eligible_degrees.is_(None),
                Job.eligible_degrees == "",
                Job.eligible_degrees.ilike(f"%{degree}%"),
            )
        )

    # ---- Eligibility — batch year ----
    batch_year = params.get("batch_year")
    if batch_year is not None:
        yr = str(batch_year)
        query = query.filter(
            or_(
                Job.eligible_batches.is_(None),
                Job.eligible_batches == "",
                Job.eligible_batches.like(f"%{yr}%"),
            )
        )

    # ---- Eligibility — CGPA: jobs whose bar ≤ student's CGPA ----
    min_cgpa = params.get("min_cgpa")
    if min_cgpa is not None:
        query = query.filter(
            or_(Job.min_cgpa.is_(None), Job.min_cgpa <= min_cgpa)
        )

    # ---- Salary — unified filter covering CTC and stipend ----
    # salary_min: ctc_min OR stipend ≥ value
    salary_min = params.get("salary_min")
    if salary_min is not None:
        query = query.filter(
            or_(
                Job.ctc_min  >= salary_min,
                Job.stipend  >= salary_min,
            )
        )

    # salary_max: ctc_max OR stipend ≤ value
    salary_max = params.get("salary_max")
    if salary_max is not None:
        query = query.filter(
            or_(
                Job.ctc_max  <= salary_max,
                Job.stipend  <= salary_max,
            )
        )

    # ---- Legacy CTC-specific aliases (kept for backward compat) ----
    ctc_min_gte = params.get("ctc_min_gte")
    if ctc_min_gte is not None:
        query = query.filter(Job.ctc_min >= ctc_min_gte)

    ctc_max_lte = params.get("ctc_max_lte")
    if ctc_max_lte is not None:
        query = query.filter(Job.ctc_max <= ctc_max_lte)

    # ---- Deadline ----
    deadline_after = params.get("deadline_after")
    now = datetime.now(timezone.utc)
    if deadline_after is not None:
        query = query.filter(
            or_(
                Job.application_deadline.is_(None),
                Job.application_deadline > deadline_after,
            )
        )
    else:
        # Default: hide jobs whose deadline has already passed
        query = query.filter(
            or_(
                Job.application_deadline.is_(None),
                Job.application_deadline > now,
            )
        )

    return query


def _apply_sort(query, sort_by: Optional[str], sort_order: Optional[str] = None):
    """
    Apply ORDER BY from *sort_by* (named alias or raw column name).

    *sort_order* overrides the default direction stored in _SORT_MAP when
    provided — allows callers to pass "highest_salary" with "asc" to flip.
    Unknown *sort_by* values fall back to newest-first.

    NULL values are always sorted last so missing CTC / deadline rows
    don't bubble to the top.
    """
    col, default_dir = _SORT_MAP.get(sort_by or "", _SORT_MAP["newest"])
    direction = sort_order if sort_order in ("asc", "desc") else default_dir

    order_expr = col.asc() if direction == "asc" else col.desc()
    # Wrap with NULLS LAST so NULL salaries / deadlines sort after real values
    try:
        order_expr = nulls_last(order_expr)
    except Exception:
        pass  # nulls_last not supported on all backends (SQLite in tests)

    return query.order_by(order_expr)


def _paginate(query, page: int, per_page: int, include_company: bool = True) -> dict:
    """Execute count + slice, return standard paginated envelope."""
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return {
        "items":    [j.to_dict(include_company=include_company) for j in items],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    max(1, -(-total // per_page)),
    }


# ---------------------------------------------------------------------------
# Create Job
# ---------------------------------------------------------------------------

def create_job(user_id: int, data: dict) -> dict:
    """
    Create a new job posting for the company owned by *user_id*.

    Raises:
        CompanyNotFoundError    — no company profile
        CompanyNotActiveError   — company deactivated
        CompanyNotVerifiedError — company not yet verified by admin
    """
    company = _get_verified_company(user_id)

    job = Job(company_id=company.id, posted_by_id=user_id)
    _apply_scalar_fields(job, data)
    _apply_list_fields(job, data)

    db.session.add(job)
    db.session.commit()

    return job.to_dict(include_company=True)


# ---------------------------------------------------------------------------
# Update Job
# ---------------------------------------------------------------------------

def update_job(user_id: int, job_id: int, data: dict) -> dict:
    """
    Update an existing job posting. CANCELLED jobs are immutable.
    Status transitions validated against _VALID_STATUS_TRANSITIONS.

    Raises:
        JobNotFoundError               — missing / soft-deleted
        JobPermissionError             — caller doesn't own this job
        InvalidJobStatusTransitionError— illegal status change
    """
    company, job = _get_own_job(user_id, job_id)

    if job.status == JobStatus.CANCELLED:
        raise JobPermissionError("Cancelled jobs cannot be modified.")

    if "status" in data:
        new_status = JobStatus(data["status"])
        if new_status != job.status:
            allowed = _VALID_STATUS_TRANSITIONS.get(job.status, set())
            if new_status not in allowed:
                raise InvalidJobStatusTransitionError(
                    job.status.value, new_status.value
                )

    _apply_scalar_fields(job, data)
    _apply_list_fields(job, data)

    db.session.commit()
    return job.to_dict(include_company=True)


# ---------------------------------------------------------------------------
# Delete Job (soft)
# ---------------------------------------------------------------------------

def delete_job(user_id: int, job_id: int) -> dict:
    """
    Soft-delete a job posting. Sets deleted_at and status → CANCELLED.

    Raises:
        JobNotFoundError  — missing / already deleted
        JobPermissionError— caller doesn't own this job
    """
    _company, job = _get_own_job(user_id, job_id)

    job.deleted_at = datetime.now(timezone.utc)
    job.status     = JobStatus.CANCELLED

    db.session.commit()
    return {"id": job.id, "deleted": True}


# ---------------------------------------------------------------------------
# Get Single Job
# ---------------------------------------------------------------------------

def get_job(job_id: int, include_company: bool = True) -> dict:
    """
    Return a single non-deleted job by ID.

    Raises:
        JobNotFoundError — not found or soft-deleted
    """
    job = Job.query.filter(
        Job.id == job_id,
        Job.deleted_at.is_(None),
    ).first()
    if job is None:
        raise JobNotFoundError(job_id)
    return job.to_dict(include_company=include_company)


# ---------------------------------------------------------------------------
# Get Company's Own Jobs
# ---------------------------------------------------------------------------

def get_company_jobs(
    user_id: int,
    status: Optional[str] = None,
    job_type: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "newest",
    sort_order: Optional[str] = None,
    page: int = 1,
    per_page: int = 20,
) -> dict:
    """
    Paginated list of jobs for the company of *user_id*.
    No verification check — company sees own drafts pre-verification.

    Filters: status, job_type, search (title / description).
    Sorting: same named aliases as search_jobs.
    """
    company = Company.query.filter_by(user_id=user_id).first()
    if company is None:
        raise CompanyNotFoundError()

    # Build on top of _build_base_query with open_only=False so the
    # company sees all statuses including DRAFT and CLOSED.
    query = _build_base_query(open_only=False).filter(
        Job.company_id == company.id
    )

    params = {"search": search, "job_type": job_type, "status": status}
    query  = _apply_search_filters(query, params)
    query  = _apply_sort(query, sort_by, sort_order)

    result = _paginate(query, page, per_page, include_company=False)
    result["company_id"] = company.id
    return result


# ---------------------------------------------------------------------------
# Get Active Jobs  (public / student view — backward-compatible wrapper)
# ---------------------------------------------------------------------------

def get_active_jobs(
    search: Optional[str] = None,
    job_type: Optional[str] = None,
    location: Optional[str] = None,
    is_remote: Optional[bool] = None,
    company_id: Optional[int] = None,
    min_cgpa: Optional[float] = None,
    batch_year: Optional[int] = None,
    department: Optional[str] = None,
    degree: Optional[str] = None,
    ctc_min_gte: Optional[float] = None,
    ctc_max_lte: Optional[float] = None,
    deadline_after: Optional[datetime] = None,
    sort_by: str = "newest",
    sort_order: Optional[str] = None,
    page: int = 1,
    per_page: int = 20,
) -> dict:
    """
    Backward-compatible wrapper — delegates to search_jobs with open_only=True.
    All existing callers continue to work unchanged.
    """
    return search_jobs(
        search=search,
        job_type=job_type,
        location=location,
        is_remote=is_remote,
        company_id=company_id,
        min_cgpa=min_cgpa,
        batch_year=batch_year,
        department=department,
        degree=degree,
        ctc_min_gte=ctc_min_gte,
        ctc_max_lte=ctc_max_lte,
        deadline_after=deadline_after,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        per_page=per_page,
        open_only=True,
    )


# ---------------------------------------------------------------------------
# search_jobs  —  advanced unified search (new)
# ---------------------------------------------------------------------------

def search_jobs(
    # ---- Text ----
    search: Optional[str] = None,           # title OR company name OR description
    title: Optional[str] = None,            # title only
    company_name: Optional[str] = None,     # company name only
    # ---- IDs ----
    company_id: Optional[int] = None,
    # ---- Categorical ----
    job_type: Optional[str] = None,
    status: Optional[str] = None,           # admin / company only
    location: Optional[str] = None,
    is_remote: Optional[bool] = None,
    # ---- Eligibility ----
    department: Optional[str] = None,
    degree: Optional[str] = None,
    batch_year: Optional[int] = None,
    min_cgpa: Optional[float] = None,
    # ---- Salary (unified — covers CTC and stipend) ----
    salary_min: Optional[float] = None,
    salary_max: Optional[float] = None,
    # ---- Legacy CTC-specific (kept for compat with SearchJobSchema) ----
    ctc_min_gte: Optional[float] = None,
    ctc_max_lte: Optional[float] = None,
    # ---- Deadline ----
    deadline_after: Optional[datetime] = None,
    # ---- Sort ----
    sort_by: str = "newest",
    sort_order: Optional[str] = None,
    # ---- Pagination ----
    page: int = 1,
    per_page: int = 20,
    # ---- Scope ----
    open_only: bool = True,                 # False for admin / company views
) -> dict:
    """
    Unified advanced job search. All filters are optional and composable.

    Sort aliases
    ------------
    newest          → created_at DESC  (default)
    oldest          → created_at ASC
    highest_salary  → ctc_max   DESC  (NULLs last)
    lowest_salary   → ctc_min   ASC   (NULLs last)
    deadline        → application_deadline ASC (NULLs last)

    Raw column names (backward-compat):
    created_at, application_deadline, ctc_min, ctc_max, title

    Invalid sort_by values fall back to "newest". Invalid enum strings
    (job_type, status) are silently ignored — filter skipped, no error.
    """
    params = {
        "search":         search,
        "title":          title,
        "company_name":   company_name,
        "company_id":     company_id,
        "job_type":       job_type,
        "status":         status,
        "location":       location,
        "is_remote":      is_remote,
        "department":     department,
        "degree":         degree,
        "batch_year":     batch_year,
        "min_cgpa":       min_cgpa,
        "salary_min":     salary_min,
        "salary_max":     salary_max,
        "ctc_min_gte":    ctc_min_gte,
        "ctc_max_lte":    ctc_max_lte,
        "deadline_after": deadline_after,
    }

    query = _build_base_query(open_only=open_only)
    query = _apply_search_filters(query, params)
    query = _apply_sort(query, sort_by, sort_order)

    result = _paginate(query, page, per_page, include_company=True)

    # Echo applied filters back so the route / frontend can reflect state
    result["filters"] = {k: v for k, v in params.items() if v is not None}
    result["filters"]["sort_by"]    = sort_by
    result["filters"]["sort_order"] = sort_order

    return result
