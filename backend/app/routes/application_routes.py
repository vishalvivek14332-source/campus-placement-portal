"""
Application Blueprint  —  /api/applications/*

Role enforcement
----------------
POST   /applications/                     student only   (apply for job)
DELETE /applications/<id>                 student only   (withdraw application)
GET    /applications/student/applications student only   (own application history)
GET    /applications/<id>                 any auth       (single application — view checked in service)
GET    /applications/company/applications company only   (applicants for company's jobs)
PATCH  /applications/<id>                 company only   (update status & offer details)
GET    /applications/                     admin only     (unified advanced search across platform)
"""

from marshmallow import ValidationError
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app.schemas.application_schemas import (
    ApplyJobSchema,
    UpdateApplicationStatusSchema,
    SearchApplicationSchema,
)
from app.services.application_service import (
    apply_for_job,
    withdraw_application,
    get_application,
    get_student_applications,
    get_company_applicants,
    update_application_status,
    search_applications,
    ApplicationNotFoundError,
    ApplicationPermissionError,
    DuplicateApplicationError,
    JobNotFoundError,
    JobNotOpenError,
    ApplicationDeadlinePassedError,
    StudentNotEligibleError,
    StudentNotFoundError,
    CompanyNotFoundError,
    InvalidStatusTransitionError,
    WithdrawalNotAllowedError,
)
from app.utils.decorators import student_required, company_required, admin_required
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

application_bp = Blueprint("applications", __name__)

_apply_schema  = ApplyJobSchema()
_status_schema = UpdateApplicationStatusSchema()
_search_schema = SearchApplicationSchema()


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


def _handle_service_error(exc: Exception):
    if isinstance(exc, ApplicationNotFoundError):
        return not_found(exc.message)
    if isinstance(exc, JobNotFoundError):
        return not_found(exc.message)
    if isinstance(exc, (StudentNotFoundError, CompanyNotFoundError)):
        return not_found(exc.message)
    if isinstance(exc, ApplicationPermissionError):
        return forbidden(exc.message)
    if isinstance(exc, (JobNotOpenError, ApplicationDeadlinePassedError, DuplicateApplicationError, InvalidStatusTransitionError, WithdrawalNotAllowedError)):
        return conflict(exc.message)
    if isinstance(exc, StudentNotEligibleError):
        return bad_request(exc.message, details={"reasons": exc.reasons})
    return server_error()


# ---------------------------------------------------------------------------
# POST /api/applications/   —   apply for job (student)
# ---------------------------------------------------------------------------

@application_bp.post("/")
@jwt_required()
@student_required
def apply_route():
    """Submit a new job application."""
    data, err = _load_json(_apply_schema)
    if err:
        return err

    try:
        result = apply_for_job(_uid(), data)
    except Exception as exc:
        return _handle_service_error(exc)

    return created_response(data=result, message="Application submitted successfully.")


# ---------------------------------------------------------------------------
# DELETE /api/applications/<id>   —   withdraw application (student)
# ---------------------------------------------------------------------------

@application_bp.delete("/<int:application_id>")
@jwt_required()
@student_required
def withdraw_route(application_id: int):
    """Withdraw student's own application."""
    try:
        result = withdraw_application(_uid(), application_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Application withdrawn successfully.")


# ---------------------------------------------------------------------------
# GET /api/applications/student/applications   —   own applications (student)
# ---------------------------------------------------------------------------

@application_bp.get("/student/applications")
@jwt_required()
@student_required
def student_applications_route():
    """List applications submitted by the logged-in student."""
    params, err = _load_args(_search_schema)
    if err:
        return err

    try:
        result = get_student_applications(_uid(), **params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/applications/<id>   —   single application details (any auth)
# ---------------------------------------------------------------------------

@application_bp.get("/<int:application_id>")
@jwt_required()
def get_application_route(application_id: int):
    """Get single application details (permissions checked in service)."""
    try:
        result = get_application(_uid(), _role(), application_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/applications/company/applications   —   company applicants (company)
# ---------------------------------------------------------------------------

@application_bp.get("/company/applications")
@jwt_required()
@company_required
def company_applications_route():
    """List applicants for jobs posted by the logged-in company."""
    params, err = _load_args(_search_schema)
    if err:
        return err

    try:
        result = get_company_applicants(_uid(), **params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# PATCH /api/applications/<id>   —   update application status (company)
# ---------------------------------------------------------------------------

@application_bp.patch("/<int:application_id>")
@jwt_required()
@company_required
def update_status_route(application_id: int):
    """Update status and optional offer details for an application."""
    data, err = _load_json(_status_schema)
    if err:
        return err

    try:
        result = update_application_status(_uid(), application_id, data)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Application status updated successfully.")


# ---------------------------------------------------------------------------
# GET /api/applications/   —   admin advanced search (admin)
# ---------------------------------------------------------------------------

@application_bp.get("/")
@jwt_required()
def search_applications_route():
    """List or search applications dynamically based on caller role."""
    params, err = _load_args(_search_schema)
    if err:
        return err

    role = _role()
    try:
        if role == "student":
            result = get_student_applications(_uid(), **params)
        elif role == "company":
            result = get_company_applicants(_uid(), **params)
        else:
            result = search_applications(**params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)
