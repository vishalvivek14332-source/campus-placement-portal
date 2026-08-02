"""
Company service layer.

All database operations and business logic for the Company module.
Routes call these functions and catch the domain exceptions defined here.

Public API:
    get_my_profile(user_id)
    get_company_by_id(company_id)
    list_companies(filters, page, per_page)          # admin
    update_profile(user_id, data)
    update_contact(user_id, data)
    upload_logo(user_id, file)
    delete_logo(user_id)
    verify_company(company_id, admin_user_id, reason)
    unverify_company(company_id, admin_user_id, reason)
    activate_company(company_id, admin_user_id, reason)
    deactivate_company(company_id, admin_user_id, reason)
    get_dashboard(user_id)
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import or_, func

from app.extensions import db
from app.models.user import User
from app.models.company import Company
from app.models.enums import JobStatus, ApplicationStatus
from app.utils.file_handler import (
    save_company_logo,
    delete_file,
    FileValidationError,
)


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------

class CompanyNotFoundError(Exception):
    pass


class CompanyPermissionError(Exception):
    def __init__(self, message="You do not have permission to perform this action."):
        super().__init__(message)
        self.message = message


class CompanyAlreadyVerifiedError(Exception):
    pass


class CompanyAlreadyUnverifiedError(Exception):
    pass


class FileUploadError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_company_for_user(user_id: int) -> Company:
    """Return the Company profile owned by *user_id*."""
    company = Company.query.filter_by(user_id=user_id).first()
    if company is None:
        raise CompanyNotFoundError("Company profile not found for this account.")
    return company


def _get_company_by_id(company_id: int) -> Company:
    company = Company.query.get(company_id)
    if company is None or company.deleted_at is not None:
        raise CompanyNotFoundError(f"Company with id={company_id} not found.")
    return company


def _get_user(user_id: int) -> User:
    user = User.query.get(user_id)
    if user is None:
        raise CompanyNotFoundError("User account not found.")
    return user


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def get_my_profile(user_id: int) -> dict:
    """Return the full company profile for the currently logged-in company user."""
    company = _get_company_for_user(user_id)
    return company.to_dict(include_user=True)


def get_company_by_id(company_id: int) -> dict:
    """
    Return a company's profile by its ID.
    Accessible by admins and the owning company user.
    """
    company = _get_company_by_id(company_id)
    return company.to_dict(include_user=True)


def list_companies(
    page: int = 1,
    per_page: int = 20,
    industry: Optional[str] = None,
    is_verified: Optional[bool] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    city: Optional[str] = None,
    country: Optional[str] = None,
) -> dict:
    """
    Paginated list of all companies with optional filters. Admin only.
    """
    query = (
        Company.query
        .join(Company.user)
        .filter(Company.deleted_at.is_(None))
    )

    if industry:
        query = query.filter(Company.industry.ilike(f"%{industry}%"))
    if is_verified is not None:
        query = query.filter(Company.is_verified == is_verified)
    if is_active is not None:
        query = query.filter(Company.is_active == is_active)
    if city:
        query = query.filter(Company.city.ilike(f"%{city}%"))
    if country:
        query = query.filter(Company.country.ilike(f"%{country}%"))
    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Company.name.ilike(term),
                Company.industry.ilike(term),
                User.email.ilike(term),
                Company.hr_email.ilike(term),
            )
        )

    total = query.count()
    companies = (
        query
        .order_by(Company.name.asc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    return {
        "items":    [c.to_dict(include_user=True) for c in companies],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    max(1, -(-total // per_page)),
    }


# ---------------------------------------------------------------------------
# Update — Profile
# ---------------------------------------------------------------------------

def update_profile(user_id: int, data: dict) -> dict:
    """
    Update company identity / metadata fields (PATCH — only sent fields updated).
    """
    company = _get_company_for_user(user_id)

    COMPANY_FIELDS = (
        "name", "legal_name", "website", "description", "industry",
        "linkedin_url", "company_size", "founded_year",
        "headquarters", "address", "city", "state", "country",
    )
    for field in COMPANY_FIELDS:
        if field in data:
            setattr(company, field, data[field])

    db.session.commit()
    return company.to_dict(include_user=True)


# ---------------------------------------------------------------------------
# Update — Contact / HR Details
# ---------------------------------------------------------------------------

def update_contact(user_id: int, data: dict) -> dict:
    """
    Update HR / recruiter contact details on the Company row and optionally
    the phone on the User row.
    """
    user    = _get_user(user_id)
    company = _get_company_for_user(user_id)

    COMPANY_CONTACT_FIELDS = ("hr_name", "hr_email", "hr_phone")
    for field in COMPANY_CONTACT_FIELDS:
        if field in data:
            setattr(company, field, data[field])

    if "phone" in data:
        user.phone = data["phone"]

    db.session.commit()
    return company.to_dict(include_user=True)


# ---------------------------------------------------------------------------
# Logo Upload / Delete
# ---------------------------------------------------------------------------

def upload_logo(user_id: int, file) -> dict:
    """
    Validate, save a new company logo, remove old one, persist URL.
    Returns {"logo_url": "..."}.
    """
    company = _get_company_for_user(user_id)

    try:
        new_url = save_company_logo(file, company_id=company.id)
    except FileValidationError as exc:
        raise FileUploadError(exc.message)

    old_url = company.logo_url
    company.logo_url = new_url
    db.session.commit()

    delete_file(old_url)   # after commit — safe to clean up old file

    return {"logo_url": company.logo_url}


def delete_logo(user_id: int) -> dict:
    """Remove the company logo from disk and clear the DB column."""
    company = _get_company_for_user(user_id)

    old_url = company.logo_url
    if not old_url:
        return {"logo_url": None, "message": "No logo to delete."}

    company.logo_url = None
    db.session.commit()
    delete_file(old_url)

    return {"logo_url": None}


# ---------------------------------------------------------------------------
# Admin — Verification
# ---------------------------------------------------------------------------

def verify_company(company_id: int, admin_user_id: int, reason: Optional[str] = None) -> dict:
    """
    Mark a company as verified. Admin only.
    Idempotent — verifying an already-verified company raises an error.
    """
    company = _get_company_by_id(company_id)

    if company.is_verified:
        raise CompanyAlreadyVerifiedError(
            f"Company '{company.name}' is already verified."
        )

    company.is_verified = True
    db.session.commit()

    return {
        "id":          company.id,
        "name":        company.name,
        "is_verified": company.is_verified,
        "verified_by": admin_user_id,
        "reason":      reason,
    }


def unverify_company(company_id: int, admin_user_id: int, reason: Optional[str] = None) -> dict:
    """Revoke verification from a company. Admin only."""
    company = _get_company_by_id(company_id)

    if not company.is_verified:
        raise CompanyAlreadyUnverifiedError(
            f"Company '{company.name}' is not currently verified."
        )

    company.is_verified = False
    db.session.commit()

    return {
        "id":          company.id,
        "name":        company.name,
        "is_verified": company.is_verified,
        "actioned_by": admin_user_id,
        "reason":      reason,
    }


# ---------------------------------------------------------------------------
# Admin — Activate / Deactivate
# ---------------------------------------------------------------------------

def activate_company(company_id: int, admin_user_id: int, reason: Optional[str] = None) -> dict:
    """Re-activate a deactivated company account. Admin only."""
    company = _get_company_by_id(company_id)

    company.is_active = True
    # Also re-activate the owning user account
    if company.user:
        company.user.is_active = True

    db.session.commit()

    return {
        "id":          company.id,
        "name":        company.name,
        "is_active":   company.is_active,
        "actioned_by": admin_user_id,
        "reason":      reason,
    }


def deactivate_company(company_id: int, admin_user_id: int, reason: Optional[str] = None) -> dict:
    """
    Deactivate a company account (soft — no data deleted).
    The owning user is also deactivated so they cannot log in.
    Admin only.
    """
    company = _get_company_by_id(company_id)

    company.is_active = False
    if company.user:
        company.user.is_active = False

    db.session.commit()

    return {
        "id":          company.id,
        "name":        company.name,
        "is_active":   company.is_active,
        "actioned_by": admin_user_id,
        "reason":      reason,
    }


# ---------------------------------------------------------------------------
# Dashboard Summary
# ---------------------------------------------------------------------------

def get_dashboard(user_id: int) -> dict:
    """
    Return aggregated statistics for the company's dashboard.

    Metrics:
      - total_jobs          : all job postings by this company
      - open_jobs           : currently open postings
      - draft_jobs          : saved but unpublished
      - closed_jobs         : closed postings
      - total_applications  : across all job postings
      - applications_by_status : breakdown per ApplicationStatus value
      - recent_jobs         : last 5 job postings (summary)
    """
    from app.models.job import Job
    from app.models.application import Application

    company = _get_company_for_user(user_id)

    # ---- Job counts ----
    all_jobs = company.jobs.filter(Job.deleted_at.is_(None))
    total_jobs  = all_jobs.count()
    open_jobs   = all_jobs.filter(Job.status == JobStatus.OPEN).count()
    draft_jobs  = all_jobs.filter(Job.status == JobStatus.DRAFT).count()
    closed_jobs = all_jobs.filter(Job.status == JobStatus.CLOSED).count()

    # ---- Application counts ----
    # Applications linked to any of this company's jobs
    company_job_ids = [j.id for j in all_jobs.with_entities(Job.id).all()]

    total_applications = 0
    applications_by_status: dict[str, int] = {s.value: 0 for s in ApplicationStatus}

    if company_job_ids:
        total_applications = (
            Application.query
            .filter(Application.job_id.in_(company_job_ids))
            .count()
        )
        # Group-by status
        rows = (
            db.session.query(Application.status, func.count(Application.id))
            .filter(Application.job_id.in_(company_job_ids))
            .group_by(Application.status)
            .all()
        )
        for status_enum, count in rows:
            applications_by_status[status_enum.value] = count

    # ---- Recent jobs (last 5) ----
    recent_jobs = (
        all_jobs
        .order_by(Job.created_at.desc())
        .limit(5)
        .all()
    )
    recent_jobs_data = [
        {
            "id":           j.id,
            "title":        j.title,
            "status":       j.status.value,
            "job_type":     j.job_type.value,
            "location":     j.location,
            "openings":     j.openings,
            "created_at":   j.created_at.isoformat(),
            "applications": (
                Application.query.filter_by(job_id=j.id).count()
            ),
        }
        for j in recent_jobs
    ]

    return {
        "company": {
            "id":          company.id,
            "name":        company.name,
            "is_verified": company.is_verified,
            "is_active":   company.is_active,
            "logo_url":    company.logo_url,
        },
        "jobs": {
            "total":  total_jobs,
            "open":   open_jobs,
            "draft":  draft_jobs,
            "closed": closed_jobs,
        },
        "applications": {
            "total":     total_applications,
            "by_status": applications_by_status,
        },
        "recent_jobs": recent_jobs_data,
    }
