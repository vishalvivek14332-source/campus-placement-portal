"""
Interview Blueprint  —  /api/interviews/*

Role enforcement
----------------
POST   /interviews/                       company only   (schedule interview)
GET    /interviews/<id>                   any auth       (single interview — view checked in service)
PUT    /interviews/<id>                   company only   (update interview)
DELETE /interviews/<id>                   company only   (cancel interview)
PATCH  /interviews/<id>/complete          company only   (complete interview)
PATCH  /interviews/<id>/feedback          company only   (record feedback + drive application state)
GET    /interviews/company/interviews     company only   (own job postings' interviews)
GET    /interviews/student/interviews     student only   (own interviews)
GET    /interviews/                       admin only     (unified advanced search across platform)

Controllers stay thin: validate with Marshmallow, resolve the caller's
own company/student profile where needed for scoping, call exactly one
interview_service function, translate the result/exception into a
standard JSON envelope. All business logic lives in interview_service.py.
"""

from marshmallow import ValidationError
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app.models.company import Company
from app.models.student import Student
from app.models.enums import ApplicationStatus

from app.schemas.interview_schemas import (
    ScheduleInterviewSchema,
    UpdateInterviewSchema,
    SearchInterviewSchema,
)
from app.services.interview_service import (
    schedule_interview,
    get_interview,
    update_interview,
    cancel_interview,
    complete_interview,
    record_feedback,
    search_interviews,
    InterviewNotFoundError,
    InterviewPermissionError,
    ApplicationNotFoundError,
    CompanyNotFoundError,
    ApplicationRejectedError,
    ApplicationAlreadySelectedError,
    PastInterviewTimeError,
    OverlappingInterviewError,
    InvalidStatusTransitionError,
    InterviewNotEditableError,
    InterviewAlreadyCompletedError,
    InterviewAlreadyCancelledError,
    InterviewNotYetDueError,
    InvalidScoreError,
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

interview_bp = Blueprint("interviews", __name__)

_schedule_schema = ScheduleInterviewSchema()
_update_schema = UpdateInterviewSchema()
_search_schema = SearchInterviewSchema()

_APPLICATION_STATUS_VALUES = [s.value for s in ApplicationStatus]


# ---------------------------------------------------------------------------
# Identity / body-parsing helpers
# ---------------------------------------------------------------------------

def _uid() -> int:
    return int(get_jwt_identity())


def _role() -> str:
    return get_jwt().get("role", "")


def _load_json(schema):
    """Parse + validate the JSON body against *schema*. Returns (data, err_response)."""
    body = request.get_json(silent=True)
    if body is None:
        return None, None, bad_request(
            "Request body must be valid JSON with Content-Type: application/json."
        )
    try:
        return body, schema.load(body), None
    except ValidationError as exc:
        return body, None, validation_error(exc.messages)


def _load_args(schema):
    try:
        return schema.load(request.args), None
    except ValidationError as exc:
        return None, validation_error(exc.messages)


def _only_supplied(raw: dict, loaded: dict) -> dict:
    """
    Restrict a schema-loaded dict down to keys the client actually sent,
    so a PATCH/PUT-style partial update never overwrites a field with a
    schema load_default the caller never provided.

    scheduled_at is special-cased: it only exists in *loaded* (post_load
    combines interview_date + interview_time into it), so it's kept
    whenever either of those two raw keys was supplied.
    """
    filtered = {}
    for key, value in loaded.items():
        if key == "scheduled_at":
            if "interview_date" in raw or "interview_time" in raw:
                filtered[key] = value
            continue
        if key in raw:
            filtered[key] = value
    return filtered


def _map_search_params(loaded: dict) -> dict:
    """
    Translate SearchInterviewSchema's field names ("mode"/"status") to
    the names interview_service.search_interviews expects
    ("interview_mode"/"interview_status").
    """
    params = dict(loaded)
    params["interview_mode"] = params.pop("mode", None)
    params["interview_status"] = params.pop("status", None)
    return params


def _resolve_company_or_404():
    """Return the Company profile for the current caller, or a 404 response."""
    company = Company.query.filter_by(user_id=_uid()).first()
    if company is None or company.deleted_at is not None:
        return None, not_found("Company profile")
    return company, None


def _resolve_student_or_404():
    """Return the Student profile for the current caller, or a 404 response."""
    student = Student.query.filter_by(user_id=_uid()).first()
    if student is None:
        return None, not_found("Student profile")
    return student, None


def _handle_service_error(exc: Exception):
    if isinstance(exc, (InterviewNotFoundError, ApplicationNotFoundError, CompanyNotFoundError)):
        return not_found(exc.message)
    if isinstance(exc, InterviewPermissionError):
        return forbidden(exc.message)
    if isinstance(exc, InvalidScoreError):
        return bad_request(exc.message)
    if isinstance(exc, (
        ApplicationRejectedError,
        ApplicationAlreadySelectedError,
        PastInterviewTimeError,
        OverlappingInterviewError,
        InvalidStatusTransitionError,
        InterviewNotEditableError,
        InterviewAlreadyCompletedError,
        InterviewAlreadyCancelledError,
        InterviewNotYetDueError,
    )):
        return conflict(exc.message)
    return server_error()


# ---------------------------------------------------------------------------
# POST /api/interviews/   —   schedule interview (company)
# ---------------------------------------------------------------------------

@interview_bp.post("/")
@jwt_required()
@company_required
def schedule_interview_route():
    """Schedule a new interview round for an application."""
    _, data, err = _load_json(_schedule_schema)
    if err:
        return err

    try:
        result = schedule_interview(_uid(), data)
    except Exception as exc:
        return _handle_service_error(exc)

    return created_response(data=result, message="Interview scheduled successfully.")


# ---------------------------------------------------------------------------
# GET /api/interviews/<id>   —   single interview details (any auth)
# ---------------------------------------------------------------------------

@interview_bp.get("/<int:interview_id>")
@jwt_required()
def get_interview_route(interview_id: int):
    """Get single interview details (permissions checked in service)."""
    try:
        result = get_interview(_uid(), _role(), interview_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# PUT /api/interviews/<id>   —   update interview (company)
# ---------------------------------------------------------------------------

@interview_bp.put("/<int:interview_id>")
@jwt_required()
@company_required
def update_interview_route(interview_id: int):
    """Apply a partial update (reschedule, mode, venue, etc.) to an interview."""
    raw, loaded, err = _load_json(_update_schema)
    if err:
        return err

    data = _only_supplied(raw, loaded)

    try:
        result = update_interview(_uid(), interview_id, data)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Interview updated successfully.")


# ---------------------------------------------------------------------------
# DELETE /api/interviews/<id>   —   cancel interview (company)
# ---------------------------------------------------------------------------

@interview_bp.delete("/<int:interview_id>")
@jwt_required()
@company_required
def cancel_interview_route(interview_id: int):
    """Cancel an interview round. Body is optional: {"cancelled_reason": "..."}."""
    raw = request.get_json(silent=True) or {}
    try:
        loaded = _update_schema.load(raw)
    except ValidationError as exc:
        return validation_error(exc.messages)

    reason = _only_supplied(raw, loaded).get("cancelled_reason")

    try:
        result = cancel_interview(_uid(), interview_id, reason)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Interview cancelled successfully.")


# ---------------------------------------------------------------------------
# PATCH /api/interviews/<id>/complete   —   complete interview (company)
# ---------------------------------------------------------------------------

@interview_bp.patch("/<int:interview_id>/complete")
@jwt_required()
@company_required
def complete_interview_route(interview_id: int):
    """Mark an interview round as COMPLETED (only once its time has passed)."""
    try:
        result = complete_interview(_uid(), interview_id)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Interview marked as completed.")


# ---------------------------------------------------------------------------
# PATCH /api/interviews/<id>/feedback   —   record feedback (company)
# ---------------------------------------------------------------------------

@interview_bp.patch("/<int:interview_id>/feedback")
@jwt_required()
@company_required
def record_feedback_route(interview_id: int):
    """
    Record score/feedback/internal_notes/result on an interview and,
    optionally, drive the parent Application forward via
    application_status (e.g. "selected" / "rejected").
    """
    raw, loaded, err = _load_json(_update_schema)
    if err:
        return err

    data = _only_supplied(raw, loaded)

    application_status = raw.get("application_status")
    if application_status is not None:
        if application_status not in _APPLICATION_STATUS_VALUES:
            return validation_error({
                "application_status": [
                    f"must be one of: {', '.join(_APPLICATION_STATUS_VALUES)}."
                ]
            })
        data["application_status"] = application_status

    reviewer_notes = raw.get("reviewer_notes")
    if reviewer_notes is not None:
        data["reviewer_notes"] = reviewer_notes

    try:
        result = record_feedback(_uid(), interview_id, data)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Interview feedback recorded successfully.")


# ---------------------------------------------------------------------------
# GET /api/interviews/company/interviews   —   company's own interviews (company)
# ---------------------------------------------------------------------------

@interview_bp.get("/company/interviews")
@jwt_required()
@company_required
def company_interviews_route():
    """List interviews for jobs posted by the logged-in company."""
    company, err = _resolve_company_or_404()
    if err:
        return err

    params, err = _load_args(_search_schema)
    if err:
        return err

    params = _map_search_params(params)
    # Always scope to the caller's own company — never trust client input.
    params["company_id"] = company.id

    try:
        result = search_interviews(**params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/interviews/student/interviews   —   student's own interviews (student)
# ---------------------------------------------------------------------------

@interview_bp.get("/student/interviews")
@jwt_required()
@student_required
def student_interviews_route():
    """List interviews belonging to the logged-in student."""
    student, err = _resolve_student_or_404()
    if err:
        return err

    params, err = _load_args(_search_schema)
    if err:
        return err

    params = _map_search_params(params)
    # Always scope to the caller's own student profile — never trust client input.
    params["student_id"] = student.id

    try:
        result = search_interviews(**params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/interviews/   —   admin advanced search (admin)
# ---------------------------------------------------------------------------

@interview_bp.get("/")
@jwt_required()
@admin_required
def search_interviews_route():
    """Unified advanced search across all interviews (Admin only)."""
    params, err = _load_args(_search_schema)
    if err:
        return err

    params = _map_search_params(params)

    try:
        result = search_interviews(**params)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result)
