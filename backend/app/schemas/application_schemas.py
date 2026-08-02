"""
Marshmallow schemas for the Application module.

Schemas
-------
ApplyJobSchema                  POST   /api/applications/          (student)
UpdateApplicationStatusSchema   PATCH  /api/applications/:id/status (company/admin)
ApplicationResponseSchema       single application dump (outbound)
ApplicationListSchema           paginated list dump (outbound)
SearchApplicationSchema         GET    /api/applications/  (query params)

Field coverage
--------------
job_id, status, cover_letter, resume_url,
reviewer_notes, offer_ctc, offer_letter_url, joining_date,
pagination (page, per_page)
"""

from datetime import date

from marshmallow import (
    Schema,
    fields,
    validate,
    validates,
    validates_schema,
    ValidationError,
    pre_load,
    EXCLUDE,
)

from app.models.enums import ApplicationStatus

# ---------------------------------------------------------------------------
# Constants — reuse existing enum as single source of truth
# ---------------------------------------------------------------------------

_STATUS_VALUES = [s.value for s in ApplicationStatus]

_COVER_LETTER_MAX = 5_000
_NOTES_MAX        = 2_000
_URL_SCHEMES      = {"http", "https"}
_OFFER_CTC_MAX    = 999_999_999.99

# Valid forward transitions — mirrors Application.VALID_TRANSITIONS on the
# model, duplicated here only for early, user-friendly validation errors.
# The service/model layer remains the authoritative enforcement point.
_VALID_TRANSITIONS: dict[str, set] = {
    ApplicationStatus.APPLIED.value: {
        ApplicationStatus.UNDER_REVIEW.value,
        ApplicationStatus.REJECTED.value,
    },
    ApplicationStatus.UNDER_REVIEW.value: {
        ApplicationStatus.SHORTLISTED.value,
        ApplicationStatus.REJECTED.value,
    },
    ApplicationStatus.SHORTLISTED.value: {
        ApplicationStatus.INTERVIEW_SCHEDULED.value,
        ApplicationStatus.REJECTED.value,
    },
    ApplicationStatus.INTERVIEW_SCHEDULED.value: {
        ApplicationStatus.SELECTED.value,
        ApplicationStatus.REJECTED.value,
    },
    ApplicationStatus.SELECTED.value: set(),
    ApplicationStatus.REJECTED.value: set(),
}


def _strip_all(data: dict) -> dict:
    return {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}


# ---------------------------------------------------------------------------
# 1. ApplyJobSchema  —  POST /api/applications/
# ---------------------------------------------------------------------------

class ApplyJobSchema(Schema):
    """
    Validates a student's request to apply to a job.

    job_id is required. cover_letter is optional free text. resume_url,
    when supplied, overrides the student's on-file resume snapshot for
    this specific application; otherwise the service falls back to the
    student's stored resume.
    """

    class Meta:
        unknown = EXCLUDE

    job_id = fields.Int(
        required=True,
        validate=validate.Range(min=1, error="job_id must be a positive integer."),
    )
    cover_letter = fields.Str(
        load_default=None,
        validate=validate.Length(
            max=_COVER_LETTER_MAX,
            error=f"cover_letter cannot exceed {_COVER_LETTER_MAX} characters.",
        ),
    )
    resume_url = fields.Url(
        load_default=None,
        schemes=_URL_SCHEMES,
        error_messages={"invalid": "resume_url must be a valid http(s) URL."},
    )

    @pre_load
    def strip_strings(self, data, **kwargs):
        return _strip_all(data)

    @validates("cover_letter")
    def cover_letter_not_blank_if_provided(self, value):
        if value is not None and not value.strip():
            raise ValidationError("cover_letter cannot be blank or whitespace only.")


# ---------------------------------------------------------------------------
# 2. UpdateApplicationStatusSchema  —  PATCH /api/applications/:id/status
# ---------------------------------------------------------------------------

class UpdateApplicationStatusSchema(Schema):
    """
    Validates a company/admin request to change an application's status.

    status is required and must be a valid ApplicationStatus value.
    reviewer_notes is optional context for the decision.
    Offer fields (offer_ctc, offer_letter_url, joining_date) are only
    meaningful when status == 'selected', enforced via validates_schema.
    """

    class Meta:
        unknown = EXCLUDE

    status = fields.Str(
        required=True,
        validate=validate.OneOf(
            _STATUS_VALUES,
            error=f"status must be one of: {', '.join(_STATUS_VALUES)}.",
        ),
    )
    reviewer_notes = fields.Str(
        load_default=None,
        validate=validate.Length(
            max=_NOTES_MAX,
            error=f"reviewer_notes cannot exceed {_NOTES_MAX} characters.",
        ),
    )

    # ---- Offer details (only valid when status == 'selected') ----
    offer_ctc = fields.Decimal(
        load_default=None,
        places=2,
        validate=validate.Range(
            min=0, max=_OFFER_CTC_MAX,
            error=f"offer_ctc must be between 0 and {_OFFER_CTC_MAX}.",
        ),
    )
    offer_letter_url = fields.Url(
        load_default=None,
        schemes=_URL_SCHEMES,
        error_messages={"invalid": "offer_letter_url must be a valid http(s) URL."},
    )
    joining_date = fields.Date(
        load_default=None,
        format="%Y-%m-%d",
    )

    @pre_load
    def strip_strings(self, data, **kwargs):
        return _strip_all(data)

    @validates("reviewer_notes")
    def notes_not_blank_if_provided(self, value):
        if value is not None and not value.strip():
            raise ValidationError("reviewer_notes cannot be blank or whitespace only.")

    @validates("joining_date")
    def joining_date_not_in_past(self, value):
        if value is not None and value < date.today():
            raise ValidationError("joining_date cannot be in the past.")

    @validates_schema
    def offer_fields_require_selected_status(self, data, **kwargs):
        """Offer details are only meaningful when transitioning to SELECTED."""
        offer_fields_present = any(
            data.get(f) is not None
            for f in ("offer_ctc", "offer_letter_url", "joining_date")
        )
        if offer_fields_present and data.get("status") != ApplicationStatus.SELECTED.value:
            raise ValidationError(
                {"status": [
                    "offer_ctc, offer_letter_url, and joining_date can only "
                    "be set when status is 'selected'."
                ]}
            )

    @validates_schema
    def rejection_reason_recommended(self, data, **kwargs):
        """
        Soft guidance: rejecting without notes is allowed but discouraged.
        Not a hard failure — left as a no-op placeholder for future policy
        (e.g. mandatory rejection reason) without breaking existing callers.
        """
        return  # intentionally permissive; documents the decision point


# ---------------------------------------------------------------------------
# 3. Pagination  (inlined — reused by list & search schemas)
# ---------------------------------------------------------------------------

class _PaginationMixin(Schema):
    """Shared pagination fields — page & per_page."""

    page     = fields.Int(load_default=1,  validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))


# ---------------------------------------------------------------------------
# 4. SearchApplicationSchema  —  GET /api/applications/  (query params)
# ---------------------------------------------------------------------------

class SearchApplicationSchema(_PaginationMixin):
    """
    Query-string parameters for listing / filtering applications.

    Used by:
      - Students   : their own application history (job title/status filters)
      - Companies  : applications to their job postings
      - Admins     : all applications across the platform

    Unknown query keys are silently ignored.
    """

    class Meta:
        unknown = EXCLUDE

    # ---- Filters ----
    status     = fields.Str(
        load_default=None,
        validate=validate.OneOf(_STATUS_VALUES),
    )
    job_id     = fields.Int(load_default=None, validate=validate.Range(min=1))
    student_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    company_id = fields.Int(load_default=None, validate=validate.Range(min=1))

    # ---- Targeted filters ----
    student_name = fields.Str(load_default=None)
    company_name = fields.Str(load_default=None)
    job_title    = fields.Str(load_default=None)
    department   = fields.Str(load_default=None)
    batch_year   = fields.Int(load_default=None)

    # ---- Free text (job title / student name / company name) ----
    search = fields.Str(
        load_default=None,
        validate=validate.Length(max=200, error="search query too long (max 200 chars)."),
    )

    # ---- Date range on created_at ----
    applied_after  = fields.DateTime(load_default=None, format="iso")
    applied_before = fields.DateTime(load_default=None, format="iso")

    # ---- Sorting ----
    sort_by = fields.Str(
        load_default="created_at",
    )
    sort_order = fields.Str(
        load_default=None,
        validate=validate.OneOf(["asc", "desc"]),
    )

    @validates_schema
    def date_range_valid(self, data, **kwargs):
        after  = data.get("applied_after")
        before = data.get("applied_before")
        if after and before and after > before:
            raise ValidationError(
                {"applied_before": ["applied_before must be after applied_after."]}
            )


# ---------------------------------------------------------------------------
# 5. ApplicationResponseSchema  —  single application dump
# ---------------------------------------------------------------------------

class _JobSnippetSchema(Schema):
    """Minimal job info embedded in an application response."""
    id         = fields.Int()
    title      = fields.Str()
    job_type   = fields.Str()
    location   = fields.Str(allow_none=True)
    company_id = fields.Int()


class _StudentSnippetSchema(Schema):
    """Minimal student info embedded in an application response."""
    id          = fields.Int()
    roll_number = fields.Str()
    department  = fields.Str()
    batch_year  = fields.Int()
    cgpa        = fields.Float(allow_none=True)


class ApplicationResponseSchema(Schema):
    """
    Full serialisation of an Application ORM object for API responses.
    Dump-only — never used for loading.
    """

    id         = fields.Int(dump_default=None)
    student_id = fields.Int()
    job_id     = fields.Int()
    status     = fields.Str()

    cover_letter = fields.Str(allow_none=True)
    resume_url   = fields.Str(allow_none=True)

    reviewed_by_id = fields.Int(allow_none=True)
    reviewer_notes = fields.Str(allow_none=True)

    shortlisted_at = fields.DateTime(allow_none=True, format="iso")
    selected_at    = fields.DateTime(allow_none=True, format="iso")
    rejected_at    = fields.DateTime(allow_none=True, format="iso")

    offer_ctc        = fields.Float(allow_none=True)
    offer_letter_url = fields.Str(allow_none=True)
    joining_date     = fields.Date(allow_none=True, format="%Y-%m-%d")

    created_at = fields.DateTime(format="iso")
    updated_at = fields.DateTime(format="iso")

    # Nested snippets (populated by service when requested)
    job     = fields.Nested(_JobSnippetSchema, allow_none=True)
    student = fields.Nested(_StudentSnippetSchema, allow_none=True)


# ---------------------------------------------------------------------------
# 6. ApplicationListSchema  —  paginated list dump
# ---------------------------------------------------------------------------

class ApplicationListSchema(Schema):
    """
    Wraps a list of ApplicationResponseSchema objects with pagination
    metadata. Used as the shape of GET /api/applications/ responses.
    """

    items    = fields.List(fields.Nested(ApplicationResponseSchema))
    total    = fields.Int()
    page     = fields.Int()
    per_page = fields.Int()
    pages    = fields.Int()

    # Applied filter echo-back (useful for frontend state)
    filters = fields.Dict(keys=fields.Str(), values=fields.Raw(), dump_default={})
