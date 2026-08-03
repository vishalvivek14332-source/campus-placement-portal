"""
Company Blueprint  —  /api/companies/*

Role enforcement:
  - /companies/me/*          → company role only (own data)
  - /companies/              → admin only (list)
  - /companies/:id           → admin or owning company
  - /companies/:id/verify    → admin only
  - /companies/:id/unverify  → admin only
  - /companies/:id/activate  → admin only
  - /companies/:id/deactivate→ admin only

Endpoints:
  GET    /api/companies/me                   Get own company profile
  PATCH  /api/companies/me                   Update profile (identity/metadata)
  PATCH  /api/companies/me/contact           Update HR / contact details
  POST   /api/companies/me/logo              Upload company logo
  DELETE /api/companies/me/logo              Delete company logo
  GET    /api/companies/me/dashboard         Company dashboard summary

  GET    /api/companies/                     List all companies     (admin)
  GET    /api/companies/:id                  Get company by ID      (admin | company owner)
  POST   /api/companies/:id/verify           Verify company         (admin)
  POST   /api/companies/:id/unverify         Revoke verification    (admin)
  POST   /api/companies/:id/activate         Activate company       (admin)
  POST   /api/companies/:id/deactivate       Deactivate company     (admin)
"""

from marshmallow import ValidationError
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app.schemas.company_schemas import (
    CompanyProfileUpdateSchema,
    CompanyContactUpdateSchema,
    CompanyVerifySchema,
    CompanyStatusUpdateSchema,
    CompanyListQuerySchema,
)
from app.services.company_service import (
    get_my_profile,
    get_company_by_id,
    list_companies,
    update_profile,
    update_contact,
    upload_logo,
    delete_logo,
    get_dashboard,
    verify_company,
    unverify_company,
    activate_company,
    deactivate_company,
    CompanyNotFoundError,
    CompanyPermissionError,
    CompanyAlreadyVerifiedError,
    CompanyAlreadyUnverifiedError,
    FileUploadError,
)
from app.utils.decorators import company_required, admin_required, roles_required
from app.utils.responses import (
    success_response,
    validation_error,
    bad_request,
    not_found,
    forbidden,
    conflict,
    server_error,
)

company_bp = Blueprint("companies", __name__)

# Singleton schema instances
_profile_update_schema  = CompanyProfileUpdateSchema()
_contact_update_schema  = CompanyContactUpdateSchema()
_verify_schema          = CompanyVerifySchema()
_status_schema          = CompanyStatusUpdateSchema()
_list_query_schema      = CompanyListQuerySchema()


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


def _load_json_optional(schema):
    """Like _load_json but returns empty dict (not error) when body is absent."""
    body = request.get_json(silent=True) or {}
    try:
        return schema.load(body), None
    except ValidationError as exc:
        return None, validation_error(exc.messages)


def _current_user_id() -> int:
    return int(get_jwt_identity())


def _current_role() -> str:
    return get_jwt().get("role", "")


def _handle_not_found(exc: CompanyNotFoundError):
    return not_found(str(exc))


def _handle_service_error(exc):
    if isinstance(exc, CompanyNotFoundError):
        return not_found(str(exc))
    if isinstance(exc, CompanyPermissionError):
        return forbidden(exc.message)
    if isinstance(exc, (CompanyAlreadyVerifiedError, CompanyAlreadyUnverifiedError)):
        return conflict(str(exc))
    if isinstance(exc, FileUploadError):
        return bad_request(exc.message)
    return server_error()


# ---------------------------------------------------------------------------
# GET /api/companies/me
# ---------------------------------------------------------------------------

@company_bp.get("/me")
@jwt_required()
@company_required
def get_my_profile_route():
    """Return the full profile of the currently authenticated company user."""
    try:
        data = get_my_profile(_current_user_id())
    except CompanyNotFoundError as exc:
        return _handle_not_found(exc)
    except Exception:
        return server_error()
    return success_response(data=data)


# ---------------------------------------------------------------------------
# PATCH /api/companies/me
# ---------------------------------------------------------------------------

@company_bp.route("/me", methods=["PATCH", "PUT"])
@jwt_required()
@company_required
def update_profile_route():
    """
    Update company identity and metadata (PATCH — only sent fields updated).

    Updateable fields:
        name, legal_name, website, description, industry, linkedin_url,
        company_size, founded_year, headquarters,
        address, city, state, country
    """
    data, err = _load_json(_profile_update_schema)
    if err:
        return err
    if not data:
        return bad_request("No updateable fields provided.")
    try:
        result = update_profile(_current_user_id(), data)
    except Exception as exc:
        return _handle_service_error(exc)
    return success_response(data=result, message="Company profile updated.")


# ---------------------------------------------------------------------------
# PATCH /api/companies/me/contact
# ---------------------------------------------------------------------------

@company_bp.patch("/me/contact")
@jwt_required()
@company_required
def update_contact_route():
    """
    Update HR contact details and/or the recruiter's own phone number.

    Updateable fields: hr_name, hr_email, hr_phone, phone
    """
    data, err = _load_json(_contact_update_schema)
    if err:
        return err
    if not data:
        return bad_request("No contact fields provided.")
    try:
        result = update_contact(_current_user_id(), data)
    except Exception as exc:
        return _handle_service_error(exc)
    return success_response(data=result, message="Contact details updated.")


# ---------------------------------------------------------------------------
# POST /api/companies/me/logo
# ---------------------------------------------------------------------------

@company_bp.post("/me/logo")
@jwt_required()
@company_required
def upload_logo_route():
    """
    Upload a company logo (JPG / PNG / WEBP / SVG, max 2 MB).

    Request: multipart/form-data   field name: 'logo'
    Returns: { logo_url: "..." }
    """
    if "logo" not in request.files:
        return bad_request("No file found. Send the image under the field name 'logo'.")

    file = request.files["logo"]
    if not file.filename:
        return bad_request("Uploaded file has no filename.")

    try:
        result = upload_logo(_current_user_id(), file)
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Company logo uploaded successfully.")


# ---------------------------------------------------------------------------
# DELETE /api/companies/me/logo
# ---------------------------------------------------------------------------

@company_bp.delete("/me/logo")
@jwt_required()
@company_required
def delete_logo_route():
    """Remove the company logo from disk and clear the stored URL."""
    try:
        result = delete_logo(_current_user_id())
    except Exception as exc:
        return _handle_service_error(exc)
    return success_response(data=result, message="Company logo removed.")


# ---------------------------------------------------------------------------
# GET /api/companies/me/dashboard
# ---------------------------------------------------------------------------

@company_bp.get("/me/dashboard")
@jwt_required()
@company_required
def dashboard_route():
    """
    Return aggregated company dashboard metrics:
      - Job counts by status (total, open, draft, closed)
      - Application counts by status (breakdown + total)
      - Last 5 job postings with application counts
    """
    try:
        data = get_dashboard(_current_user_id())
    except Exception as exc:
        return _handle_service_error(exc)
    return success_response(data=data)


# ---------------------------------------------------------------------------
# GET /api/companies/  —  admin list
# ---------------------------------------------------------------------------

@company_bp.get("/")
@jwt_required()
@admin_required
def list_companies_route():
    """
    Paginated list of all companies with optional filters. Admin only.

    Query params:
        page, per_page, industry, is_verified, is_active,
        search, city, country
    """
    try:
        params = _list_query_schema.load(request.args)
    except ValidationError as exc:
        return validation_error(exc.messages)

    try:
        result = list_companies(
            page=params["page"],
            per_page=params["per_page"],
            industry=params.get("industry"),
            is_verified=params.get("is_verified"),
            is_active=params.get("is_active"),
            search=params.get("search"),
            city=params.get("city"),
            country=params.get("country"),
        )
    except Exception:
        return server_error()

    return success_response(data=result)


# ---------------------------------------------------------------------------
# GET /api/companies/:id  —  admin or owning company
# ---------------------------------------------------------------------------

@company_bp.get("/<int:company_id>")
@jwt_required()
@roles_required("admin", "company")
def get_company_route(company_id: int):
    """
    Get a single company profile by ID.

    - Admins can view any company.
    - Company users can only view their own profile through this route
      (they should prefer /me, but this alias is supported).
    """
    role = _current_role()
    user_id = _current_user_id()

    # Company users may only read their own profile via this endpoint
    if role == "company":
        try:
            own = get_my_profile(user_id)
        except CompanyNotFoundError as exc:
            return _handle_not_found(exc)
        if own["id"] != company_id:
            return forbidden("You can only view your own company profile.")
        return success_response(data=own)

    # Admin path — any company
    try:
        data = get_company_by_id(company_id)
    except CompanyNotFoundError:
        return not_found("Company")
    except Exception:
        return server_error()

    return success_response(data=data)


# ---------------------------------------------------------------------------
# POST /api/companies/:id/verify  —  admin only
# ---------------------------------------------------------------------------

@company_bp.post("/<int:company_id>/verify")
@jwt_required()
@admin_required
def verify_company_route(company_id: int):
    """
    Mark a company as verified so they can post jobs.

    Body (JSON, optional):
        reason: str
    """
    data, err = _load_json_optional(_verify_schema)
    if err:
        return err

    try:
        result = verify_company(
            company_id=company_id,
            admin_user_id=_current_user_id(),
            reason=data.get("reason"),
        )
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Company verified successfully.")


# ---------------------------------------------------------------------------
# POST /api/companies/:id/unverify  —  admin only
# ---------------------------------------------------------------------------

@company_bp.post("/<int:company_id>/unverify")
@jwt_required()
@admin_required
def unverify_company_route(company_id: int):
    """Revoke a company's verified status."""
    data, err = _load_json_optional(_verify_schema)
    if err:
        return err

    try:
        result = unverify_company(
            company_id=company_id,
            admin_user_id=_current_user_id(),
            reason=data.get("reason"),
        )
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Company verification revoked.")


# ---------------------------------------------------------------------------
# POST /api/companies/:id/activate  —  admin only
# ---------------------------------------------------------------------------

@company_bp.post("/<int:company_id>/activate")
@jwt_required()
@admin_required
def activate_company_route(company_id: int):
    """Re-activate a deactivated company account."""
    data, err = _load_json_optional(_status_schema)
    if err:
        return err

    try:
        result = activate_company(
            company_id=company_id,
            admin_user_id=_current_user_id(),
            reason=data.get("reason"),
        )
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Company account activated.")


# ---------------------------------------------------------------------------
# POST /api/companies/:id/deactivate  —  admin only
# ---------------------------------------------------------------------------

@company_bp.post("/<int:company_id>/deactivate")
@jwt_required()
@admin_required
def deactivate_company_route(company_id: int):
    """
    Deactivate a company account (soft — no data deleted).
    The owning user is also deactivated so they cannot log in.
    """
    data, err = _load_json_optional(_status_schema)
    if err:
        return err

    try:
        result = deactivate_company(
            company_id=company_id,
            admin_user_id=_current_user_id(),
            reason=data.get("reason"),
        )
    except Exception as exc:
        return _handle_service_error(exc)

    return success_response(data=result, message="Company account deactivated.")
