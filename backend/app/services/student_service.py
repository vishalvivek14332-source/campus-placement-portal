"""
Student service layer.

All database operations and business logic for the Student module.
Routes call these functions; exceptions propagate up and are caught
by the route layer which converts them to HTTP responses.

Public API:
    get_my_profile(user_id)
    get_student_by_id(student_id)
    list_students(filters, page, per_page)           # admin
    update_profile(user_id, data)
    update_academic(user_id, data)
    update_skills(user_id, skills)
    update_links(user_id, data)
    update_projects(user_id, projects)
    update_github(user_id, url)
    update_linkedin(user_id, url)
    update_portfolio(user_id, url)
    upload_resume(user_id, file)
    upload_profile_picture(user_id, file)
    delete_resume(user_id)
"""

from typing import Optional

from sqlalchemy import or_, func

from app.extensions import db
from app.models.user import User
from app.models.student import Student
from app.utils.file_handler import (
    save_resume,
    save_profile_picture,
    delete_file,
    FileValidationError,
)


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------

class StudentNotFoundError(Exception):
    pass


class StudentPermissionError(Exception):
    pass


class FileUploadError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_student_for_user(user_id: int) -> Student:
    """
    Return the Student profile for *user_id*.
    Raises StudentNotFoundError if no profile exists.
    """
    student = Student.query.filter_by(user_id=user_id).first()
    if student is None:
        raise StudentNotFoundError(
            "Student profile not found for this account."
        )
    return student


def _get_user(user_id: int) -> User:
    user = User.query.get(user_id)
    if user is None:
        raise StudentNotFoundError("User account not found.")
    return user


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def get_my_profile(user_id: int) -> dict:
    """Return the full student profile for the currently logged-in student."""
    student = _get_student_for_user(user_id)
    return {
        "student": student.to_dict(),
        "user": student.user.to_dict()
    }


def get_student_by_id(student_id: int) -> dict:
    """
    Return a student's public profile by their student table ID.
    Used by admins and companies.
    """
    student = Student.query.get(student_id)
    if student is None:
        raise StudentNotFoundError(f"Student with id={student_id} not found.")
    return {
        "student": student.to_dict(),
        "user": student.user.to_dict()
    }


def list_students(
    page: int = 1,
    per_page: int = 20,
    department: Optional[str] = None,
    batch_year: Optional[int] = None,
    degree: Optional[str] = None,
    is_placed: Optional[bool] = None,
    is_eligible: Optional[bool] = None,
    search: Optional[str] = None,
) -> dict:
    """
    Paginated list of students with optional filters. Admin only.

    Returns:
        {
            "items": [...],
            "total": int,
            "page": int,
            "per_page": int,
            "pages": int,
        }
    """
    query = (
        Student.query
        .join(Student.user)
        .filter(User.is_active == True)  # noqa: E712
    )

    if department:
        query = query.filter(Student.department.ilike(f"%{department}%"))
    if batch_year:
        query = query.filter(Student.batch_year == batch_year)
    if degree:
        query = query.filter(Student.degree.ilike(f"%{degree}%"))
    if is_placed is not None:
        query = query.filter(Student.is_placed == is_placed)
    if is_eligible is not None:
        query = query.filter(Student.is_eligible == is_eligible)
    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                User.first_name.ilike(term),
                User.last_name.ilike(term),
                User.email.ilike(term),
                Student.roll_number.ilike(term),
            )
        )

    total = query.count()
    students = (
        query
        .order_by(Student.roll_number.asc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    return {
        "items":    [s.to_dict(include_user=True) for s in students],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    max(1, -(-total // per_page)),  # ceiling division
    }


# ---------------------------------------------------------------------------
# Update — General Profile
# ---------------------------------------------------------------------------

def update_profile(user_id: int, data: dict) -> dict:
    """
    Update personal/contact details on both the User and Student rows.

    Only keys present in *data* are updated (PATCH semantics).
    """
    user    = _get_user(user_id)
    student = _get_student_for_user(user_id)

    # User-level fields
    USER_FIELDS = ("first_name", "last_name", "phone")
    for field in USER_FIELDS:
        if field in data:
            setattr(user, field, data[field])

    # Student-level fields
    STUDENT_FIELDS = (
        "date_of_birth", "gender", "about",
        "address", "city", "state", "pincode",
        "department", "degree", "specialization", "batch_year",
        "cgpa", "backlogs", "github_url", "linkedin_url", "portfolio_url",
    )
    for field in STUDENT_FIELDS:
        if field in data:
            setattr(student, field, data[field])

    db.session.commit()
    return {
        "student": student.to_dict(),
        "user": student.user.to_dict()
    }


# ---------------------------------------------------------------------------
# Update — Academic Details
# ---------------------------------------------------------------------------

def update_academic(user_id: int, data: dict) -> dict:
    """Update academic record fields. Only supplied fields are changed."""
    student = _get_student_for_user(user_id)

    ACADEMIC_FIELDS = (
        "department", "degree", "specialization", "batch_year",
        "cgpa", "backlogs", "tenth_percentage", "twelfth_percentage",
    )
    for field in ACADEMIC_FIELDS:
        if field in data:
            setattr(student, field, data[field])

    db.session.commit()
    return {
        "student": student.to_dict(),
        "user": student.user.to_dict()
    }


# ---------------------------------------------------------------------------
# Update — Skills
# ---------------------------------------------------------------------------

def update_skills(user_id: int, skills: list[str]) -> dict:
    """Replace the student's skill list entirely."""
    student = _get_student_for_user(user_id)
    student.skills_list = skills
    db.session.commit()
    return {"skills": student.skills_list}


# ---------------------------------------------------------------------------
# Update — Social / Professional Links
# ---------------------------------------------------------------------------

def update_links(user_id: int, data: dict) -> dict:
    """
    Update one or more of: linkedin_url, github_url, portfolio_url.
    Only supplied fields are changed.
    """
    student = _get_student_for_user(user_id)

    LINK_FIELDS = ("linkedin_url", "github_url", "portfolio_url")
    for field in LINK_FIELDS:
        if field in data:
            setattr(student, field, data[field])

    db.session.commit()
    return {
        "linkedin_url":  student.linkedin_url,
        "github_url":    student.github_url,
        "portfolio_url": student.portfolio_url,
    }


# ---------------------------------------------------------------------------
# Update — Individual Link shortcuts
# ---------------------------------------------------------------------------

def update_github(user_id: int, url: str) -> dict:
    student = _get_student_for_user(user_id)
    student.github_url = url
    db.session.commit()
    return {"github_url": student.github_url}


def update_linkedin(user_id: int, url: str) -> dict:
    student = _get_student_for_user(user_id)
    student.linkedin_url = url
    db.session.commit()
    return {"linkedin_url": student.linkedin_url}


def update_portfolio(user_id: int, url: str) -> dict:
    student = _get_student_for_user(user_id)
    student.portfolio_url = url
    db.session.commit()
    return {"portfolio_url": student.portfolio_url}


# ---------------------------------------------------------------------------
# Update — Projects
# ---------------------------------------------------------------------------

def update_projects(user_id: int, projects: list[dict]) -> dict:
    """Replace the student's full project list."""
    student = _get_student_for_user(user_id)
    student.projects_list = projects
    db.session.commit()
    return {"projects": student.projects_list}


# ---------------------------------------------------------------------------
# File Uploads — Resume
# ---------------------------------------------------------------------------

def upload_resume(user_id: int, file) -> dict:
    """
    Validate, save the new resume, delete the old one, and persist the URL.

    Returns {"resume_url": "<new_url>"}.
    Raises FileUploadError on validation failure.
    """
    student = _get_student_for_user(user_id)

    try:
        new_url = save_resume(file, student_id=student.id)
    except FileValidationError as exc:
        raise FileUploadError(exc.message)

    # Remove the previously stored resume file
    old_url = student.resume_url
    student.resume_url = new_url
    db.session.commit()

    delete_file(old_url)   # after commit — don't lose the URL if commit fails

    return {"resume_url": student.resume_url}


def delete_resume(user_id: int) -> dict:
    """Remove the student's resume from disk and clear the DB column."""
    student = _get_student_for_user(user_id)

    old_url = student.resume_url
    if not old_url:
        return {"resume_url": None, "message": "No resume to delete."}

    student.resume_url = None
    db.session.commit()
    delete_file(old_url)

    return {"resume_url": None}


# ---------------------------------------------------------------------------
# File Uploads — Profile Picture
# ---------------------------------------------------------------------------

def upload_profile_picture(user_id: int, file) -> dict:
    """
    Validate, save the new profile picture, delete the old one, persist the URL.

    The URL is stored on the User row (shared with all roles).
    Returns {"profile_picture_url": "<new_url>"}.
    """
    user = _get_user(user_id)

    try:
        new_url = save_profile_picture(file, user_id=user.id)
    except FileValidationError as exc:
        raise FileUploadError(exc.message)

    old_url = user.profile_picture_url
    user.profile_picture_url = new_url
    db.session.commit()

    delete_file(old_url)

    return {"profile_picture_url": user.profile_picture_url}
