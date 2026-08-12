"""
Marshmallow schemas for the Job module.

Schemas
-------
PaginationSchema          query-string pagination params (shared)
CreateJobSchema           POST   /api/jobs/
UpdateJobSchema           PATCH  /api/jobs/:id
SearchJobSchema           GET    /api/jobs/  (query params)
JobResponseSchema         single job dump (outbound)
JobListSchema             paginated list dump (outbound)

Field coverage
--------------
title, description, responsibilities, requirements,
job_type, status, location, is_remote,
ctc_min, ctc_max, stipend,
min_cgpa, max_backlogs,
eligible_batches, eligible_departments, eligible_degrees,
required_skills,
application_deadline, expected_joining_date, openings
"""

import re
from datetime import datetime, date, timezone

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

from app.models.enums import JobType, JobStatus


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_JOB_TYPE_VALUES   = [j.value for j in JobType]
_JOB_STATUS_VALUES = [j.value for j in JobStatus]

_TITLE_MIN, _TITLE_MAX       = 3, 255
_DESC_MIN,  _DESC_MAX        = 20, 10_000
_TEXT_MAX                    = 5_000
_LOCATION_MAX                = 255
_SKILL_MAX_LEN               = 60
_SKILL_LIST_MAX              = 50
_OPENINGS_MAX                = 10_000
_CTC_MAX_VALUE               = 999_999_999.99
_BATCH_YEAR_MIN, _BATCH_YEAR_MAX = 2000, 2100
_DEPT_ITEM_MAX               = 150
_DEPT_LIST_MAX               = 50
_DEGREE_ITEM_MAX             = 100
_DEGREE_LIST_MAX             = 20


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _strip_all(data: dict) -> dict:
    if not isinstance(data, dict):
        return data
    return {
        k: (v.strip() if v.strip() != "" else None) if isinstance(v, str) else v
        for k, v in data.items()
    }


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# 1. PaginationSchema  —  shared query-string params
# ---------------------------------------------------------------------------

class PaginationSchema(Schema):
    """
    Reusable pagination query params.
    Loaded from request.args — unknown keys silently ignored (EXCLUDE).
    """

    class Meta:
        unknown = EXCLUDE

    page     = fields.Int(load_default=1,  validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))


# ---------------------------------------------------------------------------
# 2. CreateJobSchema
# ---------------------------------------------------------------------------

class CreateJobSchema(Schema):
    """
    Validates POST /api/jobs/

    Required: title, description, job_type
    Everything else is optional on creation; business rules enforced in
    validates_schema (e.g. internship requires stipend not CTC).
    """

    class Meta:
        unknown = EXCLUDE

    # ---- Core ----
    title = fields.Str(
        required=True,
        validate=validate.Length(
            min=_TITLE_MIN, max=_TITLE_MAX,
            error=f"Title must be {_TITLE_MIN}–{_TITLE_MAX} characters.",
        ),
    )
    description = fields.Str(
        required=True,
        validate=validate.Length(
            min=_DESC_MIN, max=_DESC_MAX,
            error=f"Description must be {_DESC_MIN}–{_DESC_MAX} characters.",
        ),
    )
    responsibilities = fields.Str(
        load_default=None,
        validate=validate.Length(max=_TEXT_MAX),
    )
    requirements = fields.Str(
        load_default=None,
        validate=validate.Length(max=_TEXT_MAX),
    )

    # ---- Type & Status ----
    job_type = fields.Str(
        required=True,
        validate=validate.OneOf(
            _JOB_TYPE_VALUES,
            error=f"job_type must be one of: {', '.join(_JOB_TYPE_VALUES)}.",
        ),
    )
    status = fields.Str(
        load_default=JobStatus.DRAFT.value,
        validate=validate.OneOf(
            _JOB_STATUS_VALUES,
            error=f"status must be one of: {', '.join(_JOB_STATUS_VALUES)}.",
        ),
    )

    # ---- Location ----
    location  = fields.Str(
        load_default=None,
        validate=validate.Length(max=_LOCATION_MAX),
    )
    is_remote = fields.Bool(load_default=False)

    # ---- Compensation ----
    ctc_min = fields.Decimal(
        load_default=None,
        places=2,
        validate=validate.Range(
            min=0, max=_CTC_MAX_VALUE,
            error="ctc_min must be between 0 and 999,999,999.99.",
        ),
    )
    ctc_max = fields.Decimal(
        load_default=None,
        places=2,
        validate=validate.Range(
            min=0, max=_CTC_MAX_VALUE,
            error="ctc_max must be between 0 and 999,999,999.99.",
        ),
    )
    stipend = fields.Decimal(
        load_default=None,
        places=2,
        validate=validate.Range(
            min=0, max=999_999.99,
            error="stipend must be between 0 and 999,999.99.",
        ),
    )

    # ---- Eligibility ----
    min_cgpa = fields.Decimal(
        load_default=None,
        places=2,
        validate=validate.Range(
            min=0, max=10,
            error="min_cgpa must be between 0 and 10.",
        ),
    )
    max_backlogs = fields.Int(
        load_default=0,
        validate=validate.Range(
            min=0,
            error="max_backlogs cannot be negative.",
        ),
    )
    eligible_batches = fields.List(
        fields.Int(
            validate=validate.Range(
                min=_BATCH_YEAR_MIN, max=_BATCH_YEAR_MAX,
                error=f"Batch year must be {_BATCH_YEAR_MIN}–{_BATCH_YEAR_MAX}.",
            )
        ),
        load_default=[],
        validate=validate.Length(max=10, error="Cannot specify more than 10 batch years."),
    )
    eligible_departments = fields.List(
        fields.Str(validate=validate.Length(min=1, max=_DEPT_ITEM_MAX)),
        load_default=[],
        validate=validate.Length(
            max=_DEPT_LIST_MAX,
            error=f"Cannot specify more than {_DEPT_LIST_MAX} departments.",
        ),
    )
    eligible_degrees = fields.List(
        fields.Str(validate=validate.Length(min=1, max=_DEGREE_ITEM_MAX)),
        load_default=[],
        validate=validate.Length(
            max=_DEGREE_LIST_MAX,
            error=f"Cannot specify more than {_DEGREE_LIST_MAX} degree types.",
        ),
    )

    # ---- Skills ----
    required_skills = fields.List(
        fields.Str(
            validate=validate.Length(
                min=1, max=_SKILL_MAX_LEN,
                error=f"Each skill must be 1–{_SKILL_MAX_LEN} characters.",
            )
        ),
        load_default=[],
        validate=validate.Length(
            max=_SKILL_LIST_MAX,
            error=f"Cannot list more than {_SKILL_LIST_MAX} required skills.",
        ),
    )

    # ---- Dates ----
    application_deadline = fields.DateTime(
        load_default=None,
        format="iso",
        metadata={"example": "2025-09-01T23:59:00+05:30"},
    )
    expected_joining_date = fields.Date(
        load_default=None,
        format="%Y-%m-%d",
    )

    # ---- Slots ----
    openings = fields.Int(
        load_default=None,
        validate=validate.Range(
            min=1, max=_OPENINGS_MAX,
            error=f"openings must be between 1 and {_OPENINGS_MAX}.",
        ),
    )

    # ---- Pre-load ----
    @pre_load
    def strip_strings(self, data, **kwargs):
        data = _strip_all(data)
        if isinstance(data, dict):
            if "salary_min" in data and "ctc_min" not in data:
                data["ctc_min"] = data.pop("salary_min")
            if "salary_max" in data and "ctc_max" not in data:
                data["ctc_max"] = data.pop("salary_max")
        return data

    # ---- Post-load: deduplicate lists ----
    @post_load
    def deduplicate_lists(self, data, **kwargs):
        for field in ("eligible_batches", "eligible_departments",
                      "eligible_degrees", "required_skills"):
            if field in data and data[field]:
                seen, unique = set(), []
                for item in data[field]:
                    key = str(item).lower().strip()
                    if key not in seen:
                        seen.add(key)
                        unique.append(item)
                data[field] = unique
        return data

    # ---- Cross-field validation ----
    @validates("title")
    def no_only_whitespace_title(self, value):
        if not value.strip():
            raise ValidationError("Title cannot be blank or whitespace only.")

    @validates("application_deadline")
    def deadline_in_future(self, value):
        if value is not None:
            now = _now_utc()
            if value.tzinfo is None:
                now = now.replace(tzinfo=None)
            if value <= now:
                raise ValidationError("application_deadline must be a future date/time.")

    @validates("expected_joining_date")
    def joining_date_valid(self, value):
        if value is not None and value < date.today():
            raise ValidationError("expected_joining_date cannot be in the past.")

    @validates("required_skills")
    def no_duplicate_skills(self, value):
        lower = [s.strip().lower() for s in value if s.strip()]
        if len(lower) != len(set(lower)):
            raise ValidationError("Duplicate skills are not allowed.")

    @validates_schema
    def ctc_range_valid(self, data, **kwargs):
        mn, mx = data.get("ctc_min"), data.get("ctc_max")
        if mn is not None and mx is not None and mn > mx:
            raise ValidationError(
                {"ctc_max": ["ctc_max must be greater than or equal to ctc_min."]}
            )

    @validates_schema
    def compensation_matches_job_type(self, data, **kwargs):
        """
        Internships use stipend; full-time / part-time / contract use CTC.
        Neither is strictly required on create (company may fill later),
        but mixing both signals a data error.
        """
        job_type = data.get("job_type")
        has_ctc     = data.get("ctc_min") is not None or data.get("ctc_max") is not None
        has_stipend = data.get("stipend") is not None

        if job_type == JobType.INTERNSHIP.value and has_ctc:
            raise ValidationError(
                {"ctc_min": ["Internship postings should use 'stipend', not CTC fields."]}
            )
        if job_type != JobType.INTERNSHIP.value and has_stipend:
            raise ValidationError(
                {"stipend": [
                    f"'stipend' is only valid for internship postings. "
                    f"Use 'ctc_min' / 'ctc_max' for {job_type} roles."
                ]}
            )

    @validates_schema
    def location_or_remote_required_when_open(self, data, **kwargs):
        """An OPEN posting must have either a location or be marked remote."""
        if data.get("status") == JobStatus.OPEN.value:
            if not data.get("location") and not data.get("is_remote"):
                raise ValidationError(
                    {"location": [
                        "An open job must have a location or be marked as remote."
                    ]}
                )

    @validates_schema
    def deadline_before_joining(self, data, **kwargs):
        deadline = data.get("application_deadline")
        joining  = data.get("expected_joining_date")
        if deadline and joining:
            deadline_date = deadline.date() if hasattr(deadline, "date") else deadline
            if deadline_date >= joining:
                raise ValidationError(
                    {"expected_joining_date": [
                        "expected_joining_date must be after application_deadline."
                    ]}
                )


# ---------------------------------------------------------------------------
# 3. UpdateJobSchema
# ---------------------------------------------------------------------------

class UpdateJobSchema(Schema):
    """
    Validates PATCH /api/jobs/:id

    All fields optional (true PATCH semantics).
    Inherits all individual field validators from CreateJobSchema via
    explicit field re-declaration — avoids brittle inheritance while
    keeping validator parity. Cross-field validators re-run only on
    fields that are present in the payload.
    """

    class Meta:
        unknown = EXCLUDE

    # ---- Core ----
    title = fields.Str(
        validate=validate.Length(min=_TITLE_MIN, max=_TITLE_MAX)
    )
    description = fields.Str(
        validate=validate.Length(min=_DESC_MIN, max=_DESC_MAX)
    )
    responsibilities = fields.Str(
        allow_none=True,
        validate=validate.Length(max=_TEXT_MAX),
    )
    requirements = fields.Str(
        allow_none=True,
        validate=validate.Length(max=_TEXT_MAX),
    )

    # ---- Type & Status ----
    job_type = fields.Str(
        validate=validate.OneOf(_JOB_TYPE_VALUES)
    )
    status = fields.Str(
        validate=validate.OneOf(_JOB_STATUS_VALUES)
    )

    # ---- Location ----
    location  = fields.Str(allow_none=True, validate=validate.Length(max=_LOCATION_MAX))
    is_remote = fields.Bool()

    # ---- Compensation ----
    ctc_min = fields.Decimal(
        allow_none=True, places=2,
        validate=validate.Range(min=0, max=_CTC_MAX_VALUE),
    )
    ctc_max = fields.Decimal(
        allow_none=True, places=2,
        validate=validate.Range(min=0, max=_CTC_MAX_VALUE),
    )
    stipend = fields.Decimal(
        allow_none=True, places=2,
        validate=validate.Range(min=0, max=999_999.99),
    )

    # ---- Eligibility ----
    min_cgpa = fields.Decimal(
        allow_none=True, places=2,
        validate=validate.Range(min=0, max=10),
    )
    max_backlogs = fields.Int(validate=validate.Range(min=0))
    eligible_batches = fields.List(
        fields.Int(validate=validate.Range(min=_BATCH_YEAR_MIN, max=_BATCH_YEAR_MAX)),
        validate=validate.Length(max=10),
    )
    eligible_departments = fields.List(
        fields.Str(validate=validate.Length(min=1, max=_DEPT_ITEM_MAX)),
        validate=validate.Length(max=_DEPT_LIST_MAX),
    )
    eligible_degrees = fields.List(
        fields.Str(validate=validate.Length(min=1, max=_DEGREE_ITEM_MAX)),
        validate=validate.Length(max=_DEGREE_LIST_MAX),
    )

    # ---- Skills ----
    required_skills = fields.List(
        fields.Str(validate=validate.Length(min=1, max=_SKILL_MAX_LEN)),
        validate=validate.Length(max=_SKILL_LIST_MAX),
    )

    # ---- Dates ----
    application_deadline  = fields.DateTime(allow_none=True, format="iso")
    expected_joining_date = fields.Date(allow_none=True, format="%Y-%m-%d")

    # ---- Slots ----
    openings = fields.Int(
        allow_none=True,
        validate=validate.Range(min=1, max=_OPENINGS_MAX),
    )

    @pre_load
    def strip_strings(self, data, **kwargs):
        return _strip_all(data)

    @post_load
    def deduplicate_lists(self, data, **kwargs):
        for field in ("eligible_batches", "eligible_departments",
                      "eligible_degrees", "required_skills"):
            if field in data and data[field]:
                seen, unique = set(), []
                for item in data[field]:
                    key = str(item).lower().strip()
                    if key not in seen:
                        seen.add(key)
                        unique.append(item)
                data[field] = unique
        return data

    @pre_load
    def strip_strings(self, data, **kwargs):
        data = _strip_all(data)
        if isinstance(data, dict):
            if "salary_min" in data and "ctc_min" not in data:
                data["ctc_min"] = data.pop("salary_min")
            if "salary_max" in data and "ctc_max" not in data:
                data["ctc_max"] = data.pop("salary_max")
        return data

    @validates("title")
    def no_only_whitespace_title(self, value):
        if value is not None and not value.strip():
            raise ValidationError("Title cannot be blank or whitespace only.")

    @validates("application_deadline")
    def deadline_in_future(self, value):
        if value is not None:
            now = _now_utc()
            if value.tzinfo is None:
                now = now.replace(tzinfo=None)
            if value <= now:
                raise ValidationError("application_deadline must be a future date/time.")

    @validates("expected_joining_date")
    def joining_date_valid(self, value):
        if value is not None and value < date.today():
            raise ValidationError("expected_joining_date cannot be in the past.")

    @validates("required_skills")
    def no_duplicate_skills(self, value):
        if value is not None:
            lower = [s.strip().lower() for s in value if s.strip()]
            if len(lower) != len(set(lower)):
                raise ValidationError("Duplicate skills are not allowed.")

    @validates_schema
    def ctc_range_valid(self, data, **kwargs):
        mn, mx = data.get("ctc_min"), data.get("ctc_max")
        if mn is not None and mx is not None and mn > mx:
            raise ValidationError(
                {"ctc_max": ["ctc_max must be ≥ ctc_min."]}
            )

    @validates_schema
    def compensation_matches_job_type(self, data, **kwargs):
        job_type    = data.get("job_type")
        has_ctc     = data.get("ctc_min") is not None or data.get("ctc_max") is not None
        has_stipend = data.get("stipend") is not None
        if job_type == JobType.INTERNSHIP.value and has_ctc:
            raise ValidationError(
                {"ctc_min": ["Internship postings should use 'stipend', not CTC."]}
            )
        if job_type and job_type != JobType.INTERNSHIP.value and has_stipend:
            raise ValidationError(
                {"stipend": ["'stipend' is only valid for internship postings."]}
            )

    @validates_schema
    def deadline_before_joining(self, data, **kwargs):
        deadline = data.get("application_deadline")
        joining  = data.get("expected_joining_date")
        if deadline and joining:
            dl_date = deadline.date() if hasattr(deadline, "date") else deadline
            if dl_date >= joining:
                raise ValidationError(
                    {"expected_joining_date": [
                        "expected_joining_date must be after application_deadline."
                    ]}
                )

    @validates_schema
    def at_least_one_field(self, data, **kwargs):
        if not data:
            raise ValidationError("At least one field must be provided for update.")


# ---------------------------------------------------------------------------
# 4. SearchJobSchema  —  query params for GET /api/jobs/
# ---------------------------------------------------------------------------

class SearchJobSchema(PaginationSchema):
    """
    Query-string params for listing / searching jobs.
    Extends PaginationSchema (page + per_page already included).
    Unknown keys silently ignored (EXCLUDE from Meta).
    """

    # ---- Free-text ----
    search = fields.Str(
        load_default=None,
        validate=validate.Length(max=200, error="search query too long (max 200 chars)."),
    )

    # ---- Filters ----
    job_type = fields.Str(
        load_default=None,
        validate=validate.OneOf(_JOB_TYPE_VALUES),
    )
    status = fields.Str(
        load_default=None,
        validate=validate.OneOf(_JOB_STATUS_VALUES),
    )
    company_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    location   = fields.Str(
        load_default=None,
        validate=validate.Length(max=_LOCATION_MAX),
    )
    is_remote  = fields.Bool(load_default=None)

    # ---- Eligibility filters (students use these) ----
    min_cgpa = fields.Decimal(
        load_default=None, places=2,
        validate=validate.Range(min=0, max=10),
    )
    batch_year = fields.Int(
        load_default=None,
        validate=validate.Range(min=_BATCH_YEAR_MIN, max=_BATCH_YEAR_MAX),
    )
    department = fields.Str(
        load_default=None,
        validate=validate.Length(max=_DEPT_ITEM_MAX),
    )
    degree = fields.Str(
        load_default=None,
        validate=validate.Length(max=_DEGREE_ITEM_MAX),
    )

    # ---- Compensation filters ----
    ctc_min_gte = fields.Decimal(
        load_default=None, places=2,
        validate=validate.Range(min=0),
        metadata={"description": "Return jobs where ctc_min ≥ this value."},
    )
    ctc_max_lte = fields.Decimal(
        load_default=None, places=2,
        validate=validate.Range(min=0),
        metadata={"description": "Return jobs where ctc_max ≤ this value."},
    )

    # ---- Deadline ----
    deadline_after = fields.DateTime(
        load_default=None, format="iso",
        metadata={"description": "Only jobs whose deadline is after this datetime."},
    )

    # ---- Sorting ----
    sort_by = fields.Str(
        load_default="created_at",
        validate=validate.OneOf(
            ["created_at", "application_deadline", "ctc_min", "ctc_max", "title"],
            error="sort_by must be one of: created_at, application_deadline, ctc_min, ctc_max, title.",
        ),
    )
    sort_order = fields.Str(
        load_default="desc",
        validate=validate.OneOf(["asc", "desc"]),
    )

    @pre_load
    def map_sort_aliases(self, data, **kwargs):
        if not isinstance(data, dict):
            return data
        data = _strip_all(data)
        sort_by = data.get("sort_by")
        if sort_by == "newest":
            data["sort_by"] = "created_at"
            data.setdefault("sort_order", "desc")
        elif sort_by == "oldest":
            data["sort_by"] = "created_at"
            data["sort_order"] = "asc"
        elif sort_by == "deadline":
            data["sort_by"] = "application_deadline"
            data.setdefault("sort_order", "asc")
        elif sort_by == "company_name":
            data["sort_by"] = "title"
        return data

    @validates_schema
    def ctc_filter_range(self, data, **kwargs):
        gte = data.get("ctc_min_gte")
        lte = data.get("ctc_max_lte")
        if gte is not None and lte is not None and gte > lte:
            raise ValidationError(
                {"ctc_max_lte": ["ctc_max_lte must be ≥ ctc_min_gte."]}
            )


# ---------------------------------------------------------------------------
# 5. JobResponseSchema  —  single job dump
# ---------------------------------------------------------------------------

class CompanySnippetSchema(Schema):
    """Minimal company info embedded in a job response."""
    id       = fields.Int()
    name     = fields.Str()
    logo_url = fields.Str(allow_none=True)
    industry = fields.Str(allow_none=True)
    website  = fields.Str(allow_none=True)


class JobResponseSchema(Schema):
    """
    Full serialisation of a Job ORM object for API responses.
    Dump-only — never used for loading.
    """

    id           = fields.Int(dump_default=None)
    company_id   = fields.Int()
    posted_by_id = fields.Int(allow_none=True)

    # Core
    title            = fields.Str()
    description      = fields.Str()
    responsibilities = fields.Str(allow_none=True)
    requirements     = fields.Str(allow_none=True)
    job_type         = fields.Str()
    status           = fields.Str()
    location         = fields.Str(allow_none=True)
    is_remote        = fields.Bool()

    # Compensation
    ctc_min = fields.Float(allow_none=True)
    ctc_max = fields.Float(allow_none=True)
    stipend = fields.Float(allow_none=True)

    # Eligibility
    min_cgpa             = fields.Float(allow_none=True)
    max_backlogs         = fields.Int()
    eligible_batches     = fields.List(fields.Int())
    eligible_departments = fields.List(fields.Str())
    eligible_degrees     = fields.List(fields.Str())
    required_skills      = fields.List(fields.Str())

    # Dates
    application_deadline  = fields.DateTime(allow_none=True, format="iso")
    expected_joining_date = fields.Date(allow_none=True, format="%Y-%m-%d")
    openings              = fields.Int(allow_none=True)

    # Timestamps
    created_at = fields.DateTime(format="iso")
    updated_at = fields.DateTime(format="iso")

    # Nested company snippet (populated by service when include_company=True)
    company = fields.Nested(CompanySnippetSchema, allow_none=True)

    # Computed / derived (populated by service)
    applications_count = fields.Int(dump_default=0)
    is_deadline_passed = fields.Method("get_deadline_passed")

    def get_deadline_passed(self, obj) -> bool:
        dl = getattr(obj, "application_deadline", None)
        if dl is None:
            return False
        if hasattr(dl, "tzinfo") and dl.tzinfo is None:
            dl = dl.replace(tzinfo=timezone.utc)
        return dl < _now_utc()


# ---------------------------------------------------------------------------
# 6. JobListSchema  —  paginated list dump
# ---------------------------------------------------------------------------

class JobListSchema(Schema):
    """
    Wraps a list of JobResponseSchema objects with pagination metadata.
    Used as the shape of GET /api/jobs/ responses.
    """

    items    = fields.List(fields.Nested(JobResponseSchema))
    total    = fields.Int()
    page     = fields.Int()
    per_page = fields.Int()
    pages    = fields.Int()

    # Applied filter echo-back (useful for frontend state)
    filters  = fields.Dict(keys=fields.Str(), values=fields.Raw(), dump_default={})
