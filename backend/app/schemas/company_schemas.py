"""
Marshmallow schemas for the Company module.

Schemas:
  CompanyProfileUpdateSchema   — PATCH /api/companies/me
  CompanyContactUpdateSchema   — PATCH /api/companies/me/contact
  CompanyVerifySchema          — POST  /api/companies/:id/verify  (admin)
  CompanyListQuerySchema       — GET   /api/companies/             (admin)
  CompanyPublicSchema          — GET   /api/companies/:id          (dump)
"""

import re
from marshmallow import (
    Schema,
    fields,
    validate,
    validates,
    ValidationError,
    pre_load,
    EXCLUDE,
)

# ---------------------------------------------------------------------------
# Shared validators
# ---------------------------------------------------------------------------

_PHONE_RE  = re.compile(r"^\+?[\d\s\-()]{7,20}$")
_URL_SCHEMES = {"http", "https"}

_COMPANY_SIZE_CHOICES = {
    "1-10", "11-50", "51-200", "201-500",
    "501-1000", "1001-5000", "5001-10000", "10000+",
}


def _strip_all(data: dict) -> dict:
    if not isinstance(data, dict):
        return data
    return {
        k: (v.strip() if v.strip() != "" else None) if isinstance(v, str) else v
        for k, v in data.items()
    }


# ---------------------------------------------------------------------------
# 1. Company Profile Update  →  PATCH /api/companies/me
# ---------------------------------------------------------------------------

class CompanyProfileUpdateSchema(Schema):
    """
    Update company identity and metadata fields.
    All fields are optional (PATCH semantics — only sent fields updated).
    """

    class Meta:
        unknown = EXCLUDE

    # Identity
    name         = fields.Str(validate=validate.Length(min=2, max=255))
    legal_name   = fields.Str(allow_none=True, validate=validate.Length(max=255))
    website      = fields.Url(allow_none=True, schemes=_URL_SCHEMES)
    description  = fields.Str(allow_none=True, validate=validate.Length(max=3000))
    industry     = fields.Str(allow_none=True, validate=validate.Length(max=150))
    linkedin_url = fields.Url(allow_none=True, schemes=_URL_SCHEMES)

    # Contact fields (accepted on top-level profile update for single-form submission)
    contact_email = fields.Email(allow_none=True)
    contact_phone = fields.Str(allow_none=True, validate=validate.Regexp(_PHONE_RE, error="Invalid phone number."))
    hr_name       = fields.Str(allow_none=True, validate=validate.Length(max=150))
    hr_email      = fields.Email(allow_none=True)
    hr_phone      = fields.Str(allow_none=True, validate=validate.Regexp(_PHONE_RE, error="Invalid HR phone number."))
    phone         = fields.Str(allow_none=True, validate=validate.Regexp(_PHONE_RE, error="Invalid phone number."))

    # Metadata
    company_size = fields.Str(
        allow_none=True,
        validate=validate.OneOf(
            _COMPANY_SIZE_CHOICES,
            error=(
                f"company_size must be one of: "
                f"{', '.join(sorted(_COMPANY_SIZE_CHOICES))}."
            ),
        ),
    )
    founded_year = fields.Int(
        allow_none=True,
        validate=validate.Range(min=1800, max=2100),
    )
    headquarters = fields.Str(allow_none=True, validate=validate.Length(max=255))

    # Location
    address = fields.Str(allow_none=True, validate=validate.Length(max=500))
    city    = fields.Str(allow_none=True, validate=validate.Length(max=100))
    state   = fields.Str(allow_none=True, validate=validate.Length(max=100))
    country = fields.Str(allow_none=True, validate=validate.Length(max=100))

    @validates("linkedin_url")
    def valid_linkedin(self, value):
        if value:
            from urllib.parse import urlparse
            domain = (urlparse(value).netloc or "").lower()
            if not (domain == "linkedin.com" or domain.endswith(".linkedin.com")):
                raise ValidationError("Please provide a valid LinkedIn company URL.")

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 2. Contact / HR Details Update  →  PATCH /api/companies/me/contact
# ---------------------------------------------------------------------------

class CompanyContactUpdateSchema(Schema):
    """
    Update recruiter contact / HR point-of-contact details.
    Separate from the profile so the recruiter can delegate contact
    updates without touching branding fields.
    """

    hr_name  = fields.Str(allow_none=True, validate=validate.Length(max=150))
    hr_email = fields.Email(allow_none=True)
    hr_phone = fields.Str(
        allow_none=True,
        validate=validate.Regexp(_PHONE_RE, error="Invalid HR phone number."),
    )

    # User-level contact (the account holder's phone on the User row)
    phone = fields.Str(
        allow_none=True,
        validate=validate.Regexp(_PHONE_RE, error="Invalid phone number."),
    )

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 3. Admin Verification  →  POST /api/companies/:id/verify
#                           POST /api/companies/:id/unverify
# ---------------------------------------------------------------------------

class CompanyVerifySchema(Schema):
    """Body payload for the admin verify / unverify action."""

    reason = fields.Str(
        load_default=None,
        validate=validate.Length(max=500),
        metadata={"description": "Optional reason for the verification decision."},
    )

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 4. Admin Activate / Deactivate  →  POST /api/companies/:id/activate|deactivate
# ---------------------------------------------------------------------------

class CompanyStatusUpdateSchema(Schema):
    """Reason field for activate / deactivate actions."""

    reason = fields.Str(
        load_default=None,
        validate=validate.Length(max=500),
    )

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 5. List Query Params  →  GET /api/companies/  (admin)
# ---------------------------------------------------------------------------

class CompanyListQuerySchema(Schema):
    """Query-string parameters for the admin company list endpoint."""

    class Meta:
        unknown = EXCLUDE

    page        = fields.Int(load_default=1,  validate=validate.Range(min=1))
    per_page    = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    industry    = fields.Str(load_default=None)
    is_verified = fields.Bool(load_default=None)
    is_active   = fields.Bool(load_default=None)
    search      = fields.Str(load_default=None, validate=validate.Length(max=100))
    city        = fields.Str(load_default=None)
    country     = fields.Str(load_default=None)
    sort_by     = fields.Str(load_default=None)
    sort_order  = fields.Str(load_default=None)

