"""
Marshmallow schemas for authentication endpoints.

Each schema covers one direction:
  - *Input* schemas (load)  : validate & deserialise request JSON.
  - *Output* schemas (dump) : serialise ORM objects into response JSON.

Validation errors raised by schema.load() are caught in the route and
converted to 422 responses via the validation_error() helper.
"""

import re

from marshmallow import (
    Schema,
    fields,
    validate,
    validates,
    validates_schema,
    ValidationError,
    pre_load,
    post_load,
)

from app.models.enums import UserRole

# ---------------------------------------------------------------------------
# Reusable validators
# ---------------------------------------------------------------------------

_PASSWORD_MIN = 8
_PASSWORD_RE = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).+$"
)
_PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")


def _validate_password_strength(value: str):
    if len(value) < _PASSWORD_MIN:
        raise ValidationError(
            f"Password must be at least {_PASSWORD_MIN} characters."
        )
    if not _PASSWORD_RE.match(value):
        raise ValidationError(
            "Password must contain at least one uppercase letter, "
            "one lowercase letter, and one digit."
        )


# ---------------------------------------------------------------------------
# Student Registration
# ---------------------------------------------------------------------------

class StudentRegisterSchema(Schema):
    """Validates POST /api/auth/register/student"""

    # ---- User fields ----
    email = fields.Email(required=True)
    password = fields.Str(
        required=True,
        load_only=True,
        validate=_validate_password_strength,
    )
    first_name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )
    last_name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )
    phone = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Regexp(_PHONE_RE, error="Invalid phone number format."),
    )

    # ---- Student profile fields ----
    roll_number = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=50),
    )
    department = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=150),
    )
    degree = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=100),
    )
    specialization = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=150),
    )
    batch_year = fields.Int(
        required=True,
        validate=validate.Range(min=2000, max=2100),
    )
    cgpa = fields.Decimal(
        load_default=None,
        allow_none=True,
        places=2,
        validate=validate.Range(min=0, max=10),
    )

    @pre_load
    def strip_strings(self, data, **kwargs):
        """Strip leading/trailing whitespace from string fields and map empty strings to None."""
        if not isinstance(data, dict):
            return data
        return {
            k: (v.strip() if v.strip() != "" else None) if isinstance(v, str) else v
            for k, v in data.items()
        }


# ---------------------------------------------------------------------------
# Company Registration
# ---------------------------------------------------------------------------

class CompanyRegisterSchema(Schema):
    """Validates POST /api/auth/register/company"""

    # ---- User fields ----
    email = fields.Email(required=True)
    password = fields.Str(
        required=True,
        load_only=True,
        validate=_validate_password_strength,
    )
    first_name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )
    last_name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )
    phone = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Regexp(_PHONE_RE, error="Invalid phone number format."),
    )

    # ---- Company profile fields ----
    company_name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=255),
    )
    industry = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=150),
    )
    website = fields.Url(load_default=None, allow_none=True, schemes={"http", "https"})
    description = fields.Str(load_default=None, allow_none=True)
    headquarters = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=255),
    )
    hr_name = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=150),
    )
    hr_email = fields.Email(load_default=None, allow_none=True)
    hr_phone = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Regexp(_PHONE_RE, error="Invalid HR phone number format."),
    )

    @pre_load
    def strip_strings(self, data, **kwargs):
        if not isinstance(data, dict):
            return data
        return {
            k: (v.strip() if v.strip() != "" else None) if isinstance(v, str) else v
            for k, v in data.items()
        }


# ---------------------------------------------------------------------------
# Login (shared for all roles)
# ---------------------------------------------------------------------------

class LoginSchema(Schema):
    """Validates POST /api/auth/login"""

    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)

    @pre_load
    def strip_email(self, data, **kwargs):
        if "email" in data and isinstance(data["email"], str):
            data["email"] = data["email"].strip().lower()
        return data


# ---------------------------------------------------------------------------
# Token Refresh
# ---------------------------------------------------------------------------

class TokenRefreshSchema(Schema):
    """Validates POST /api/auth/refresh  (body is optional — token in header)"""
    # The refresh token is supplied via the Authorization header by
    # flask-jwt-extended; no body fields are strictly required, but we
    # accept an optional device_id for future token-family tracking.
    device_id = fields.Str(load_default=None, validate=validate.Length(max=128))


# ---------------------------------------------------------------------------
# Change Password
# ---------------------------------------------------------------------------

class ChangePasswordSchema(Schema):
    """Validates POST /api/auth/change-password"""

    current_password = fields.Str(required=True, load_only=True)
    new_password = fields.Str(
        required=True,
        load_only=True,
        validate=_validate_password_strength,
    )
    confirm_password = fields.Str(required=True, load_only=True)

    @validates_schema
    def passwords_match(self, data, **kwargs):
        if data.get("new_password") != data.get("confirm_password"):
            raise ValidationError(
                {"confirm_password": ["New password and confirm password do not match."]}
            )

    @validates_schema
    def new_differs_from_old(self, data, **kwargs):
        if data.get("current_password") == data.get("new_password"):
            raise ValidationError(
                {"new_password": ["New password must differ from current password."]}
            )


# ---------------------------------------------------------------------------
# Response schemas (dump-only — for documenting what we send back)
# ---------------------------------------------------------------------------

class TokenPairSchema(Schema):
    """Shape of the token pair returned on login / refresh."""
    access_token = fields.Str()
    refresh_token = fields.Str()
    token_type = fields.Str()
    expires_in = fields.Int()   # seconds


class AuthUserSchema(Schema):
    """Minimal user representation embedded in auth responses."""
    id = fields.Int()
    email = fields.Email()
    role = fields.Str()
    first_name = fields.Str()
    last_name = fields.Str()
    full_name = fields.Str()
    is_verified = fields.Bool()
    is_active = fields.Bool()


class AuthResponseSchema(Schema):
    """Full shape of a successful login / register response body."""
    success = fields.Bool()
    message = fields.Str()
    data = fields.Dict()
