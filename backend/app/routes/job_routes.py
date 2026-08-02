"""
Job Blueprint  —  /api/jobs/*

Role enforcement
----------------
POST   /jobs/                     company only   (create)
GET    /jobs/                     any auth       (search/list — open_only scope varies by role)
GET    /jobs/<id>                 any auth
PUT    /jobs/<id>                 company only   (full update)
PATCH  /jobs/<id>                 company only   (partial update)
DELETE /jobs/<id>                 company only   (soft-delete)
PATCH  /jobs/<id>/close           company only
PATCH  /jobs/<id>/reopen          company only
GET    /jobs/company/jobs         company only   (own postings, all statuses)
GET    /jobs/student/jobs         student only   (open jobs, eligibility-filtered)

Admin users may call any endpoint; role guards permit admin + the stated role.
"""

from decimal import Decimal

from marshmallow import ValidationError
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app.schemas.job_schemas import (
    CreateJobSchema,
    UpdateJobSchema,
    SearchJobSchema,
    PaginationSchema,
)
from app.services.job_service import (
    create_job,
    update_job,
    delete_job,
    get_job,
    get_company_jobs,
    search_jobs,
    JobNotFoundError,
    JobPermissionError,
    CompanyNotFoundError,
    CompanyNotVerifiedError,
    CompanyNotActiveError,
    InvalidJobStatusTransitionError,
)
from app.utils.decorators import roles_required, company_required, student_required
from app.utils.responses import (
    success_response,
    created_response,
    validation_error,
    bad_request,
    not_found,
    forbidden,
    conflict,
    server_error,
)

job_bp = Blueprint("jobs", __name__)

# Singleton schema instances
_create_schema      = CreateJobSchema()
_update_schema      = UpdateJobSchema()
_search_schema      = SearchJobSchema()
_pagination_schema  = PaginationSchema()

# Named sort aliases the service accepts; SearchJobSchema only knows raw column
# names, so we translate before passing to the service.
_SORT_ALIASES = {
    "newest", "oldest", "highest_salary", "lowest_salary", "deadline",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _uid() -> int:
    return int(get_jwt_identity())


def _role() -> str:
    return get_jwt().get("role", "")


def _load_json(schema):
    body = request.get_json(silent=True)
    if body is None:
        return None, bad_request(
            "Request body must be valid JSON with Content-Type: application/json."
        )
    try:
        return schema.load(body), None
    except ValidationError as exc:
        return None, validation_error(exc.messages)


def _load_args(schema):
    try:
        return schema.load(request.args), None
    except ValidationError as exc:
        return None, validation_error(exc.messages)


def _decimal_safe(value):
    """Convert Decimal to float for service layer (service expects plain numerics)."""
    return float(value) if isinstance(value, Decimal) else value


def _normalise_search_params(params: dict) -> dict:
    """
    Convert SearchJobSchema output to search_jobs kwargs.

    - Accepts named sort aliases that bypass SearchJobSchema's OneOf
      validator via the raw query string (schema will reject them, so
      we read sort_by directly from request.args before schema loading).
    - Converts Decimal fields to float.
    """
    # Pluck sort_by from raw args BEFORE schema validation so named aliases
    # pass through even though SearchJobSchema constrains sort_by to raw cols.
    raw_sort = request.args.get("sort_by", "newest")
    sort_by  = raw_sort if raw_sort in _SORT_ALIASES else params.get("sort_by", "newest")

    return {
        "search":         params.get("search"),
        "company_id":     params.get("company_id"),
        "job_type":       params.get("job_type"),
        "status":         params.get("status"),
        "location":       params.get("location"),
        "is_remote":      params.get("is_remote"),
        "min_cgpa":       _decimal_safe(params.get("min_cgpa")),
        "batch_year":     params.get("batch_year"),
        "department":     params.get("department"),
        "degree":         params.get("degree"),
        "ctc_min_gte":    _decimal_safe(params.get("ctc_min_gte")),
        "ctc_max_lte":    _decimal_safe(params.get("ctc_max_lte")),
        # Unified salary params (read raw — not in SearchJobSchema fields)
        "salary_min":     _decimal_safe(request.args.get("salary_min")),
        "salary_max":     _decimal_safe(request.args.get("salary_max")),
        # company / title search (not in schema — read raw)
        "company_name":   request.args.get("company_name"),
        "title":          request.args.get("title"),
        "deadline_after": params.get("deadline_after"),
        "sort_by":        sort_by,
        "sort_order":     params.get("sort_order", "desc"),
        "page":           params.get("page", 1),
        "per_page":       params.get("per_page", 20),
    }


def _handle_service_error(exc: Exception):
    if isinstance(exc, JobNotFoundError):
        return not_found(exc.message)
    if isinstance(exc, JobPermissionError):
        return forbidden(exc.message)
    if isinstance(exc, CompanyNotFoundError):
        return not_found(exc.message)
    if isinstance(exc, (CompanyNotVerifiedError, CompanyNotActiveError)):
        return forbidden(exc.message)
    if isinstance(exc, InvalidJobStatusTransitionError):
        return conflict(exc.message)
    return server_error()


# ---------------------------------------------------------------------------
# POST /api/jobs/   —  create job  (company)
# ---------------------------------------------------------------------------

@job_bp.post("/")
@jwt_required()
@company_required
def create_job_route():
    """
    Create a new job posting.

    Body (JSON): CreateJobSchema fields.
    Required: title, description, job_type.
    Returns 201 with the created job.
    """
    data, err = _load_json(_create_schema)
    if err:
        return err

    try:
        result = create_job(_uid(), data)
    except Exception as exc:
        return _handle_service_error(exc)

    return created_response(data=result, message="Job created successfully.")


# ---------------------------------------------------------------------------
# GET /api/jobs/   —  list / search  (any authenticated user)
# ---------------------------------------------------------------------------

@job_bp.get("/")
@jwt_required()
def list_jobs_route():
    """
    Search and list job postings.

    Query params: SearchJobSchema fields + company_name, title,
                  salary_min, salary_max, sort aliases.

    Scope rules:
      - Students / unauthenticated-ish: open_only=True (verified companies,
        active jobs, non-expired deadlines).
      - Company users: open_only=True (public view of all open jobs; use
        GET /jobs/company/jobs for their own postings).
      - Admins: open_only=False (see all statuses across all companies).
    """
    params, err = _load_args(_search_schema)
    if err:
        return err

    role      = _role()
    open_only = role != "admin"

    kwargs = _normalise_search_params(params)
    kwargs["open_only"] = open_only

    try:
        result = search_jobs(**kwargs)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/jobs/<job_id>   —  single job  (any authenticated user)
# ---------------------------------------------------------------------------

@job_bp.get("/<int:job_id>")
@jwt_required()
def get_job_route(job_id: int):
    """
    Get a single job by ID.
    Soft-deleted jobs return 404.
    """
    try:
        result = get_job(job_id, include_company=True)
    except JobNotFoundError as exc:
        return not_found(exc.message)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# PUT /api/jobs/<job_id>   —  full update  (company owner)
# ---------------------------------------------------------------------------

@job_bp.put("/<int:job_id>")
@jwt_required()
@company_required
def replace_job_route(job_id: int):
    """
    Full replacement update of a job posting (PUT semantics).
    Uses CreateJobSchema for validation so all required fields must be sent.

    Returns 200 with the updated job.
    """
    data, err = _load_json(_create_schema)
    if err:
        return err

    try:
        result = update_job(_uid(), job_id, data)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Job updated.")


# ---------------------------------------------------------------------------
# PATCH /api/jobs/<job_id>   —  partial update  (company owner)
# ---------------------------------------------------------------------------

@job_bp.patch("/<int:job_id>")
@jwt_required()
@company_required
def update_job_route(job_id: int):
    """
    Partial update of a job posting (PATCH semantics).
    Only supplied fields are changed.

    Returns 200 with the updated job.
    """
    data, err = _load_json(_update_schema)
    if err:
        return err

    try:
        result = update_job(_uid(), job_id, data)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Job updated.")


# ---------------------------------------------------------------------------
# DELETE /api/jobs/<job_id>   —  soft-delete  (company owner)
# ---------------------------------------------------------------------------

@job_bp.delete("/<int:job_id>")
@jwt_required()
@company_required
def delete_job_route(job_id: int):
    """
    Soft-delete a job posting. Sets deleted_at and status → CANCELLED.
    Returns 200 with { id, deleted: true }.
    """
    try:
        result = delete_job(_uid(), job_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Job deleted.")


# ---------------------------------------------------------------------------
# PATCH /api/jobs/<job_id>/close   —  close job  (company owner)
# ---------------------------------------------------------------------------

@job_bp.patch("/<int:job_id>/close")
@jwt_required()
@company_required
def close_job_route(job_id: int):
    """
    Transition an OPEN job to CLOSED.
    No request body required.
    Returns 200 with the updated job.
    """
    try:
        result = update_job(_uid(), job_id, {"status": "closed"})
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Job closed.")


# ---------------------------------------------------------------------------
# PATCH /api/jobs/<job_id>/reopen   —  reopen job  (company owner)
# ---------------------------------------------------------------------------

@job_bp.patch("/<int:job_id>/reopen")
@jwt_required()
@company_required
def reopen_job_route(job_id: int):
    """
    Transition a CLOSED job back to OPEN.
    No request body required.
    Returns 200 with the updated job.
    """
    try:
        result = update_job(_uid(), job_id, {"status": "open"})
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Job reopened.")


# ---------------------------------------------------------------------------
# GET /api/jobs/company/jobs   —  own postings  (company)
# ---------------------------------------------------------------------------

@job_bp.get("/company/jobs")
@jwt_required()
@company_required
def company_jobs_route():
    """
    List all job postings belonging to the authenticated company,
    including DRAFT, CLOSED, and CANCELLED — not just OPEN.

    Query params:
        status, job_type, search, sort_by, sort_order, page, per_page
    """
    # Reuse PaginationSchema for page/per_page; pull the rest raw.
    pagination, err = _load_args(_pagination_schema)
    if err:
        return err

    raw_sort = request.args.get("sort_by", "newest")
    sort_by  = raw_sort if raw_sort in _SORT_ALIASES else raw_sort

    try:
        result = get_company_jobs(
            user_id    = _uid(),
            status     = request.args.get("status"),
            job_type   = request.args.get("job_type"),
            search     = request.args.get("search"),
            sort_by    = sort_by,
            sort_order = request.args.get("sort_order", "desc"),
            page       = pagination["page"],
            per_page   = pagination["per_page"],
        )
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/jobs/student/jobs   —  eligible open jobs  (student)
# ---------------------------------------------------------------------------

@job_bp.get("/student/jobs")
@jwt_required()
@student_required
def student_jobs_route():
    """
    List open jobs visible to students with optional eligibility filters.

    Always open_only=True. Expired-deadline jobs excluded by default.

    Query params: SearchJobSchema fields + company_name, title,
                  salary_min, salary_max, sort aliases.
    """
    params, err = _load_args(_search_schema)
    if err:
        return err

    kwargs = _normalise_search_params(params)
    kwargs["open_only"] = True

    try:
        result = search_jobs(**kwargs)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)
