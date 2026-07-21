"""
Authentication service layer.

All business logic lives here, completely decoupled from Flask's request /
response cycle.  Routes call service functions; service functions raise
domain exceptions that routes translate into HTTP responses.

This makes the logic unit-testable without an HTTP client.
"""

from datetime import datetime, timezone

from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    decode_token,
)

from app.extensions import db
from app.models.user import User
from app.models.student import Student
from app.models.company import Company
from app.models.enums import UserRole


# ---------------------------------------------------------------------------
# Domain exceptions (routes catch these and return appropriate HTTP codes)
# ---------------------------------------------------------------------------

class AuthError(Exception):
    """Base auth error — carries a human-readable message."""
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class EmailAlreadyExistsError(AuthError):
    def __init__(self, email: str):
        super().__init__(f"An account with email '{email}' already exists.", 409)


class RollNumberAlreadyExistsError(AuthError):
    def __init__(self, roll: str):
        super().__init__(f"Roll number '{roll}' is already registered.", 409)


class InvalidCredentialsError(AuthError):
    def __init__(self):
        super().__init__("Invalid email or password.", 401)


class AccountInactiveError(AuthError):
    def __init__(self):
        super().__init__("Your account has been deactivated. Contact the placement cell.", 403)


class RoleMismatchError(AuthError):
    def __init__(self, expected: str):
        super().__init__(f"This login endpoint is for {expected} accounts only.", 403)


class WrongPasswordError(AuthError):
    def __init__(self):
        super().__init__("Current password is incorrect.", 401)


# ---------------------------------------------------------------------------
# Token helpers
# ---------------------------------------------------------------------------

def _build_token_pair(user: User) -> dict:
    """
    Create an access + refresh token pair for *user*.

    Extra claims stored in the JWT payload:
        role        — UserRole value string
        email       — for convenience on the client side
        full_name   — display name
    """
    additional_claims = {
        "role": user.role.value,
        "email": user.email,
        "full_name": user.full_name,
    }
    identity = str(user.id)

    access_token = create_access_token(
        identity=identity,
        additional_claims=additional_claims,
    )
    refresh_token = create_refresh_token(
        identity=identity,
        additional_claims=additional_claims,
    )
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
    }


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

def register_student(data: dict) -> dict:
    """
    Create a User (role=STUDENT) + Student profile from validated data.

    Returns a dict with token_pair and user info.
    Raises AuthError subclasses on conflict.
    """
    email = data["email"].lower().strip()

    if User.query.filter_by(email=email).first():
        raise EmailAlreadyExistsError(email)

    if Student.query.filter_by(roll_number=data["roll_number"]).first():
        raise RollNumberAlreadyExistsError(data["roll_number"])

    # Create user
    user = User(
        email=email,
        first_name=data["first_name"],
        last_name=data["last_name"],
        phone=data.get("phone"),
        role=UserRole.STUDENT,
        is_active=True,
        is_verified=False,  # email verification flow to be added later
    )
    user.set_password(data["password"])

    db.session.add(user)
    db.session.flush()  # get user.id without committing

    # Create student profile
    student = Student(
        user_id=user.id,
        roll_number=data["roll_number"],
        department=data["department"],
        degree=data["degree"],
        specialization=data.get("specialization"),
        batch_year=data["batch_year"],
        cgpa=data.get("cgpa"),
    )
    db.session.add(student)
    db.session.commit()

    tokens = _build_token_pair(user)
    return {
        "user": user.to_dict(),
        "student": student.to_dict(),
        **tokens,
    }


def register_company(data: dict) -> dict:
    """
    Create a User (role=COMPANY) + Company profile from validated data.

    Company accounts start as unverified — an admin must verify them
    before they can post jobs (enforced at the job-posting layer).
    """
    email = data["email"].lower().strip()

    if User.query.filter_by(email=email).first():
        raise EmailAlreadyExistsError(email)

    user = User(
        email=email,
        first_name=data["first_name"],
        last_name=data["last_name"],
        phone=data.get("phone"),
        role=UserRole.COMPANY,
        is_active=True,
        is_verified=False,
    )
    user.set_password(data["password"])

    db.session.add(user)
    db.session.flush()

    company = Company(
        user_id=user.id,
        name=data["company_name"],
        industry=data.get("industry"),
        website=data.get("website"),
        description=data.get("description"),
        headquarters=data.get("headquarters"),
        hr_name=data.get("hr_name"),
        hr_email=data.get("hr_email"),
        hr_phone=data.get("hr_phone"),
        is_verified=False,  # requires admin approval
        is_active=True,
    )
    db.session.add(company)
    db.session.commit()

    tokens = _build_token_pair(user)
    return {
        "user": user.to_dict(),
        "company": company.to_dict(),
        **tokens,
    }


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def login(data: dict, expected_role: str | None = None) -> dict:
    """
    Authenticate a user by email + password.

    Args:
        data: validated dict with 'email' and 'password'.
        expected_role: if set (e.g. 'admin'), reject users of other roles.

    Returns token pair + user dict on success.
    Raises AuthError subclasses on failure.
    """
    email = data["email"].lower().strip()
    user = User.query.filter_by(email=email).first()

    # Use a timing-safe check by always calling check_password even if the
    # user doesn't exist (prevents user-enumeration via response timing).
    dummy_hash = "$2b$12$eImiTXuWVxfM37uY4JANjQ"  # bcrypt dummy
    if user is None:
        import bcrypt
        bcrypt.checkpw(b"dummy", dummy_hash.encode())
        raise InvalidCredentialsError()

    if not user.check_password(data["password"]):
        raise InvalidCredentialsError()

    if not user.is_active:
        raise AccountInactiveError()

    if expected_role and user.role.value != expected_role:
        raise RoleMismatchError(expected_role)

    # Record last login time
    user.last_login_at = datetime.now(timezone.utc)
    db.session.commit()

    tokens = _build_token_pair(user)
    return {
        "user": user.to_dict(),
        **tokens,
    }


# ---------------------------------------------------------------------------
# Token refresh
# ---------------------------------------------------------------------------

def refresh_access_token(user_id: int) -> dict:
    """
    Issue a fresh access token for an already-authenticated user.
    Called from the refresh endpoint where @jwt_required(refresh=True)
    has already validated the refresh token.
    """
    user = User.query.get(user_id)
    if user is None or not user.is_active:
        raise AccountInactiveError()

    additional_claims = {
        "role": user.role.value,
        "email": user.email,
        "full_name": user.full_name,
    }
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims=additional_claims,
    )
    return {
        "access_token": access_token,
        "token_type": "Bearer",
    }


# ---------------------------------------------------------------------------
# Password management
# ---------------------------------------------------------------------------

def change_password(user_id: int, current_password: str, new_password: str) -> None:
    """
    Verify *current_password* then update to *new_password*.
    Raises WrongPasswordError if the current password is wrong.
    """
    user = User.query.get(user_id)
    if not user or not user.check_password(current_password):
        raise WrongPasswordError()

    user.set_password(new_password)
    db.session.commit()


# ---------------------------------------------------------------------------
# Profile helpers (used by /me endpoint)
# ---------------------------------------------------------------------------

def get_profile(user_id: int) -> dict:
    """Return the full profile dict for a user (user + role-specific profile)."""
    user = User.query.get(user_id)
    if user is None:
        raise AuthError("User not found.", 404)

    result = {"user": user.to_dict()}

    if user.is_student and user.student_profile:
        result["student"] = user.student_profile.to_dict()

    if user.is_company and user.company_profile:
        result["company"] = user.company_profile.to_dict()

    return result
