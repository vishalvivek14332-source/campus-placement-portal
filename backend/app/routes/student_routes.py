"""
Student Blueprint  —  /api/students/*

All routes are JWT-protected. Role enforcement:
  - GET  /students/me/*          → student role only
  - PATCH/PUT/DELETE /students/* → student role only (own data)
  - GET  /students/              → admin only
  - GET  /students/:id           → admin or company

Endpoints:
  GET    /api/students/me                    Get own full profile
  PATCH  /api/students/me                    Update personal details
  PATCH  /api/students/me/academic           Update academic details
  PATCH  /api/students/me/skills             Replace skills list
  PATCH  /api/students/me/links              Update social links (bulk)
  PATCH  /api/students/me/github             Update GitHub URL
  PATCH  /api/students/me/linkedin           Update LinkedIn URL
  PATCH  /api/students/me/portfolio          Update portfolio URL
  PATCH  /api/students/me/projects           Replace projects list
  POST   /api/students/me/resume             Upload resume (PDF/DOCX)
  DELETE /api/students/me/resume             Delete resume
  POST   /api/students/me/profile-picture    Upload profile picture
  GET    /api/students/                      List all students (admin)
  GET    /api/students/:id                   Get student by ID (admin/company)
"""

from marshmallow import ValidationError
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.schemas.student_schemas import (
    StudentProfileUpdateSchema,
    StudentAcademicUpdateSchema,
    StudentSkillsUpdateSchema,
    StudentLinksUpdateSchema,
    StudentProjectsUpdateSchema,
    StudentGitHubUpdateSchema,
    StudentLinkedInUpdateSchema,
    StudentPortfolioUpdateSchema,
    StudentListQuerySchema,
)
from app.services.student_service import (
    get_my_profile,
    get_student_by_id,
    list_students,
    update_profile,
    update_academic,
    update_skills,
    update_links,
    update_github,
    update_linkedin,
    update_portfolio,
    update_projects,
    upload_resume,
    upload_profile_picture,
    delete_resume,
    StudentNotFoundError,
    FileUploadError,
)
from app.utils.decorators import student_required, admin_required, roles_required
from app.utils.responses import (
    success_response,
    validation_error,
    bad_request,
    not_found,
    forbidden,
    server_error,
)

student_bp = Blueprint("students", __name__)

# Singleton schema instances
_profile_update_schema   = StudentProfileUpdateSchema()
_academic_update_schema  = StudentAcademicUpdateSchema()
_skills_update_schema    = StudentSkillsUpdateSchema()
_links_update_schema     = StudentLinksUpdateSchema()
_projects_update_schema  = StudentProjectsUpdateSchema()
_github_update_schema    = StudentGitHubUpdateSchema()
_linkedin_update_schema  = StudentLinkedInUpdateSchema()
_portfolio_update_schema = StudentPortfolioUpdateSchema()
_list_query_schema       = StudentListQuerySchema()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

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


def _current_user_id() -> int:
    return int(get_jwt_identity())


def _handle_not_found(exc: StudentNotFoundError):
    return not_found(str(exc))


# ---------------------------------------------------------------------------
# GET /api/students/me
# ---------------------------------------------------------------------------

@student_bp.get("/me")
@jwt_required()
@student_required
def get_my_profile_route():
    """Return the full profile of the currently authenticated student."""
    try:
        data = get_my_profile(_current_user_id())
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=data)


# ---------------------------------------------------------------------------
# PATCH /api/students/me
# ---------------------------------------------------------------------------

@student_bp.route("/me", methods=["PATCH", "PUT"])
@jwt_required()
@student_required
def update_my_profile_route():
    """Update personal / contact details (PATCH — only sent fields updated)."""
    data, err = _load_json(_profile_update_schema)
    if err:
        return err
    if not data:
        return bad_request("No updateable fields provided.")
    try:
        result = update_profile(_current_user_id(), data)
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="Profile updated successfully.")


# ---------------------------------------------------------------------------
# PATCH /api/students/me/academic
# ---------------------------------------------------------------------------

@student_bp.patch("/me/academic")
@jwt_required()
@student_required
def update_academic_route():
    """Update academic record (PATCH — only sent fields updated)."""
    data, err = _load_json(_academic_update_schema)
    if err:
        return err
    if not data:
        return bad_request("No academic fields provided.")
    try:
        result = update_academic(_current_user_id(), data)
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="Academic details updated.")


# ---------------------------------------------------------------------------
# PATCH /api/students/me/skills
# ---------------------------------------------------------------------------

@student_bp.patch("/me/skills")
@jwt_required()
@student_required
def update_skills_route():
    """Replace the student's skill list."""
    data, err = _load_json(_skills_update_schema)
    if err:
        return err
    try:
        result = update_skills(_current_user_id(), data["skills"])
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="Skills updated.")


# ---------------------------------------------------------------------------
# PATCH /api/students/me/links   (bulk — all three social links)
# ---------------------------------------------------------------------------

@student_bp.patch("/me/links")
@jwt_required()
@student_required
def update_links_route():
    """Update LinkedIn, GitHub, and/or portfolio URLs in one request."""
    data, err = _load_json(_links_update_schema)
    if err:
        return err
    if not data:
        return bad_request("No link fields provided.")
    try:
        result = update_links(_current_user_id(), data)
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="Links updated.")


# ---------------------------------------------------------------------------
# PATCH /api/students/me/github
# ---------------------------------------------------------------------------

@student_bp.patch("/me/github")
@jwt_required()
@student_required
def update_github_route():
    """Update GitHub profile URL."""
    data, err = _load_json(_github_update_schema)
    if err:
        return err
    try:
        result = update_github(_current_user_id(), data["github_url"])
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="GitHub URL updated.")


# ---------------------------------------------------------------------------
# PATCH /api/students/me/linkedin
# ---------------------------------------------------------------------------

@student_bp.patch("/me/linkedin")
@jwt_required()
@student_required
def update_linkedin_route():
    """Update LinkedIn profile URL."""
    data, err = _load_json(_linkedin_update_schema)
    if err:
        return err
    try:
        result = update_linkedin(_current_user_id(), data["linkedin_url"])
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="LinkedIn URL updated.")


# ---------------------------------------------------------------------------
# PATCH /api/students/me/portfolio
# ---------------------------------------------------------------------------

@student_bp.patch("/me/portfolio")
@jwt_required()
@student_required
def update_portfolio_route():
    """Update portfolio URL."""
    data, err = _load_json(_portfolio_update_schema)
    if err:
        return err
    try:
        result = update_portfolio(_current_user_id(), data["portfolio_url"])
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="Portfolio URL updated.")


# ---------------------------------------------------------------------------
# PATCH /api/students/me/projects
# ---------------------------------------------------------------------------

@student_bp.patch("/me/projects")
@jwt_required()
@student_required
def update_projects_route():
    """Replace the student's full project list."""
    data, err = _load_json(_projects_update_schema)
    if err:
        return err
    try:
        result = update_projects(_current_user_id(), data["projects"])
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="Projects updated.")


# ---------------------------------------------------------------------------
# POST /api/students/me/resume
# ---------------------------------------------------------------------------

@student_bp.post("/me/resume")
@jwt_required()
@student_required
def upload_resume_route():
    """
    Upload a resume (PDF or DOCX, max 5 MB).

    Request: multipart/form-data  field name: 'resume'
    Returns: { resume_url: "..." }
    """
    if "resume" not in request.files:
        return bad_request("No file found. Send file under the field name 'resume'.")

    file = request.files["resume"]
    if not file.filename:
        return bad_request("Uploaded file has no filename.")

    try:
        result = upload_resume(_current_user_id(), file)
    except FileUploadError as exc:
        return bad_request(exc.message)
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()

    return success_response(data=result, message="Resume uploaded successfully.")


# ---------------------------------------------------------------------------
# DELETE /api/students/me/resume
# ---------------------------------------------------------------------------

@student_bp.delete("/me/resume")
@jwt_required()
@student_required
def delete_resume_route():
    """Remove the student's stored resume from disk and clear the URL."""
    try:
        result = delete_resume(_current_user_id())
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=result, message="Resume deleted.")


# ---------------------------------------------------------------------------
# POST /api/students/me/profile-picture
# ---------------------------------------------------------------------------

@student_bp.post("/me/profile-picture")
@jwt_required()
@student_required
def upload_profile_picture_route():
    """
    Upload a profile picture (JPG / PNG / WEBP, max 2 MB).

    Request: multipart/form-data  field name: 'picture'
    Returns: { profile_picture_url: "..." }
    """
    if "picture" not in request.files:
        return bad_request("No file found. Send image under the field name 'picture'.")

    file = request.files["picture"]
    if not file.filename:
        return bad_request("Uploaded file has no filename.")

    try:
        result = upload_profile_picture(_current_user_id(), file)
    except FileUploadError as exc:
        return bad_request(exc.message)
    except StudentNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()

    return success_response(data=result, message="Profile picture uploaded successfully.")


# ---------------------------------------------------------------------------
# GET /api/students/  (admin only)
# ---------------------------------------------------------------------------

@student_bp.get("/")
@jwt_required()
@admin_required
def list_students_route():
    """
    Paginated list of all students with optional filters. Admin only.

    Query params:
        page, per_page, department, batch_year, degree,
        is_placed, is_eligible, search
    """
    try:
        params = _list_query_schema.load(request.args)
    except ValidationError as exc:
        return validation_error(exc.messages)

    try:
        result = list_students(
            page=params["page"],
            per_page=params["per_page"],
            department=params.get("department"),
            batch_year=params.get("batch_year"),
            degree=params.get("degree"),
            is_placed=params.get("is_placed"),
            is_eligible=params.get("is_eligible"),
            search=params.get("search"),
        )
    except Exception:
        return server_error()

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/students/:id  (admin or company)
# ---------------------------------------------------------------------------

@student_bp.get("/<int:student_id>")
@jwt_required()
@roles_required("admin", "company")
def get_student_route(student_id: int):
    """
    Get a single student's profile by student ID.
    Accessible by admins and verified company recruiters.
    """
    try:
        data = get_student_by_id(student_id)
    except StudentNotFoundError:
        return not_found("Student")
    except Exception:
        return server_error()
    return success_response(data=data)
