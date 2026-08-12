"""
Marshmallow schemas for the Student module.

Each schema maps to a specific endpoint or group of related fields.
All schemas are load-only (input validation) unless noted as dump schemas.

Schemas:
  StudentProfileUpdateSchema   — PATCH /students/me
  StudentAcademicUpdateSchema  — PATCH /students/me/academic
  StudentSkillsUpdateSchema    — PATCH /students/me/skills
  StudentLinksUpdateSchema     — PATCH /students/me/links
  StudentProjectSchema         — single project entry (nested)
  StudentProjectsUpdateSchema  — PATCH /students/me/projects
  StudentPublicSchema          — GET  /students/:id  (dump, public view)
  StudentAdminSchema           — GET  /students/     (dump, admin list view)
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
    EXCLUDE,
)

# ---------------------------------------------------------------------------
# Shared validators
# ---------------------------------------------------------------------------

_PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")
_PINCODE_RE = re.compile(r"^\d{6}$")
_URL_SCHEMES = {"http", "https"}

_GENDER_CHOICES = {"male", "female", "other", "prefer_not_to_say"}


def _strip_all(data: dict) -> dict:
    if not isinstance(data, dict):
        return data
    return {
        k: (v.strip() if v.strip() != "" else None) if isinstance(v, str) else v
        for k, v in data.items()
    }


# ---------------------------------------------------------------------------
# 1. General Profile Update  →  PATCH /api/students/me
# ---------------------------------------------------------------------------

class StudentProfileUpdateSchema(Schema):
    """
    Update top-level personal details on the student + user record.
    All fields are optional — only supplied fields are updated (PATCH semantics).
    """
    class Meta:
        unknown = EXCLUDE

    # User-level fields
    first_name = fields.Str(validate=validate.Length(min=1, max=100))
    last_name  = fields.Str(validate=validate.Length(min=1, max=100))
    phone      = fields.Str(
        allow_none=True,
        validate=validate.Regexp(_PHONE_RE, error="Invalid phone number format."),
    )

    # Student-level personal fields
    date_of_birth = fields.Date(
        allow_none=True,
        format="%Y-%m-%d",
        metadata={"example": "2001-08-15"},
    )
    gender  = fields.Str(
        allow_none=True,
        validate=validate.OneOf(
            _GENDER_CHOICES,
            error=f"gender must be one of: {', '.join(sorted(_GENDER_CHOICES))}.",
        ),
    )
    about   = fields.Str(allow_none=True, validate=validate.Length(max=2000))
    address = fields.Str(allow_none=True, validate=validate.Length(max=500))
    city    = fields.Str(allow_none=True, validate=validate.Length(max=100))
    state   = fields.Str(allow_none=True, validate=validate.Length(max=100))
    pincode = fields.Str(
        allow_none=True,
        validate=validate.Regexp(_PINCODE_RE, error="Pincode must be a 6-digit number."),
    )

    # Academic & Link fields (accepted on top-level profile update for single-form submission)
    department     = fields.Str(allow_none=True, validate=validate.Length(max=150))
    degree         = fields.Str(allow_none=True, validate=validate.Length(max=100))
    specialization = fields.Str(allow_none=True, validate=validate.Length(max=150))
    batch_year     = fields.Int(allow_none=True, validate=validate.Range(min=2000, max=2100))
    cgpa           = fields.Decimal(allow_none=True, places=2, validate=validate.Range(min=0, max=10))
    backlogs       = fields.Int(allow_none=True, validate=validate.Range(min=0, max=50))
    github_url     = fields.Url(allow_none=True, schemes={"http", "https"})
    linkedin_url   = fields.Url(allow_none=True, schemes={"http", "https"})
    portfolio_url  = fields.Url(allow_none=True, schemes={"http", "https"})

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 2. Academic Details Update  →  PATCH /api/students/me/academic
# ---------------------------------------------------------------------------

class StudentAcademicUpdateSchema(Schema):
    """Update academic records. All fields optional (PATCH)."""

    department     = fields.Str(validate=validate.Length(min=2, max=150))
    degree         = fields.Str(validate=validate.Length(min=2, max=100))
    specialization = fields.Str(allow_none=True, validate=validate.Length(max=150))
    batch_year     = fields.Int(validate=validate.Range(min=2000, max=2100))
    cgpa = fields.Decimal(
        allow_none=True,
        places=2,
        validate=validate.Range(min=0, max=10, error="CGPA must be between 0 and 10."),
    )
    backlogs = fields.Int(
        validate=validate.Range(min=0, error="Backlogs cannot be negative."),
    )
    tenth_percentage = fields.Decimal(
        allow_none=True,
        places=2,
        validate=validate.Range(min=0, max=100),
    )
    twelfth_percentage = fields.Decimal(
        allow_none=True,
        places=2,
        validate=validate.Range(min=0, max=100),
    )

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 3. Skills Update  →  PATCH /api/students/me/skills
# ---------------------------------------------------------------------------

class StudentSkillsUpdateSchema(Schema):
    """
    Replace the student's skill list.

    'skills' is a list of non-empty strings, each ≤ 60 characters.
    The list is capped at 50 skills.
    """

    skills = fields.List(
        fields.Str(validate=validate.Length(min=1, max=60)),
        required=True,
        validate=validate.Length(max=50, error="Cannot store more than 50 skills."),
    )

    @validates("skills")
    def no_duplicate_skills(self, value):
        cleaned = [s.strip().lower() for s in value if s.strip()]
        if len(cleaned) != len(set(cleaned)):
            raise ValidationError("Duplicate skills are not allowed.")

    @post_load
    def strip_skills(self, data, **kwargs):
        data["skills"] = [s.strip() for s in data["skills"] if s.strip()]
        return data


# ---------------------------------------------------------------------------
# 4. Social / Professional Links Update  →  PATCH /api/students/me/links
# ---------------------------------------------------------------------------

class StudentLinksUpdateSchema(Schema):
    """Update one or more of the student's external profile links."""

    linkedin_url  = fields.Url(allow_none=True, schemes=_URL_SCHEMES)
    github_url    = fields.Url(allow_none=True, schemes=_URL_SCHEMES)
    portfolio_url = fields.Url(allow_none=True, schemes=_URL_SCHEMES)

    @validates("linkedin_url")
    def valid_linkedin(self, value):
        if value:
            from urllib.parse import urlparse
            domain = (urlparse(value).netloc or "").lower()
            if not (domain == "linkedin.com" or domain.endswith(".linkedin.com")):
                raise ValidationError("Please provide a valid LinkedIn profile URL.")

    @validates("github_url")
    def valid_github(self, value):
        if value:
            from urllib.parse import urlparse
            domain = (urlparse(value).netloc or "").lower()
            if not (domain == "github.com" or domain.endswith(".github.com")):
                raise ValidationError("Please provide a valid GitHub profile URL.")

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 5. Projects  →  PATCH /api/students/me/projects
# ---------------------------------------------------------------------------

class StudentProjectSchema(Schema):
    """A single project entry nested inside StudentProjectsUpdateSchema."""

    title       = fields.Str(required=True, validate=validate.Length(min=1, max=150))
    description = fields.Str(allow_none=True, validate=validate.Length(max=1000))
    tech_stack  = fields.List(
        fields.Str(validate=validate.Length(min=1, max=60)),
        load_default=[],
        validate=validate.Length(max=15),
    )
    github_url  = fields.Url(allow_none=True, schemes=_URL_SCHEMES)
    live_url    = fields.Url(allow_none=True, schemes=_URL_SCHEMES)
    start_date  = fields.Date(allow_none=True, format="%Y-%m-%d")
    end_date    = fields.Date(allow_none=True, format="%Y-%m-%d")
    is_ongoing  = fields.Bool(load_default=False)

    @validates_schema
    def date_range(self, data, **kwargs):
        start = data.get("start_date")
        end   = data.get("end_date")
        if start and end and end < start:
            raise ValidationError({"end_date": ["End date must be after start date."]})

    @pre_load
    def strip(self, data, **kwargs):
        return _strip_all(data)


class StudentProjectsUpdateSchema(Schema):
    """
    Replace the student's full projects list.
    Stored as JSON in a dedicated column (added in migration below).
    Maximum 20 projects.
    """

    projects = fields.List(
        fields.Nested(StudentProjectSchema),
        required=True,
        validate=validate.Length(max=20, error="Cannot store more than 20 projects."),
    )


# ---------------------------------------------------------------------------
# 6. GitHub Update  →  PATCH /api/students/me/github
# ---------------------------------------------------------------------------

class StudentGitHubUpdateSchema(Schema):
    github_url = fields.Url(required=True, schemes=_URL_SCHEMES)

    @validates("github_url")
    def valid_github(self, value):
        if value:
            from urllib.parse import urlparse
            domain = (urlparse(value).netloc or "").lower()
            if not (domain == "github.com" or domain.endswith(".github.com")):
                raise ValidationError("Please provide a valid GitHub profile URL.")


# ---------------------------------------------------------------------------
# 7. LinkedIn Update  →  PATCH /api/students/me/linkedin
# ---------------------------------------------------------------------------

class StudentLinkedInUpdateSchema(Schema):
    linkedin_url = fields.Url(required=True, schemes=_URL_SCHEMES)

    @validates("linkedin_url")
    def valid_linkedin(self, value):
        if value:
            from urllib.parse import urlparse
            domain = (urlparse(value).netloc or "").lower()
            if not (domain == "linkedin.com" or domain.endswith(".linkedin.com")):
                raise ValidationError("Please provide a valid LinkedIn profile URL.")


# ---------------------------------------------------------------------------
# 8. Portfolio Update  →  PATCH /api/students/me/portfolio
# ---------------------------------------------------------------------------

class StudentPortfolioUpdateSchema(Schema):
    portfolio_url = fields.Url(required=True, schemes=_URL_SCHEMES)


# ---------------------------------------------------------------------------
# 9. Admin / Public list query params  →  GET /api/students/
# ---------------------------------------------------------------------------

class StudentListQuerySchema(Schema):
    """Query-string parameters for the admin student list endpoint."""

    class Meta:
        unknown = EXCLUDE

    page        = fields.Int(load_default=1,  validate=validate.Range(min=1))
    per_page    = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    department  = fields.Str(load_default=None)
    batch_year  = fields.Int(load_default=None)
    degree      = fields.Str(load_default=None)
    is_placed   = fields.Bool(load_default=None)
    is_eligible = fields.Bool(load_default=None)
    search      = fields.Str(load_default=None, validate=validate.Length(max=100))
    sort_by     = fields.Str(load_default=None)
    sort_order  = fields.Str(load_default=None)



# ---------------------------------------------------------------------------
# 10. Dump schemas (response serialisation)
# ---------------------------------------------------------------------------

class StudentPublicSchema(Schema):
    """Public-facing student profile (safe subset — no PII like DOB/address)."""

    id             = fields.Int()
    roll_number    = fields.Str()
    department     = fields.Str()
    degree         = fields.Str()
    specialization = fields.Str()
    batch_year     = fields.Int()
    cgpa           = fields.Float()
    skills         = fields.List(fields.Str())
    about          = fields.Str()
    linkedin_url   = fields.Str()
    github_url     = fields.Str()
    portfolio_url  = fields.Str()
    is_placed      = fields.Bool()

    # Nested user info
    user = fields.Method("get_user")

    def get_user(self, obj):
        if obj.user:
            return {
                "id":         obj.user.id,
                "full_name":  obj.user.full_name,
                "email":      obj.user.email,
                "profile_picture_url": obj.user.profile_picture_url,
            }
        return None
