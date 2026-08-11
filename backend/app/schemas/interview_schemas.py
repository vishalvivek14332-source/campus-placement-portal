"""
Marshmallow schemas for the Interview module.

Schemas
-------
ScheduleInterviewSchema  POST   /api/interviews/
UpdateInterviewSchema    PUT    /api/interviews/:id
SearchInterviewSchema    GET    /api/interviews/  (query params)
InterviewResponseSchema  single interview dump (outbound)
InterviewListSchema      paginated list dump (outbound)
"""

from datetime import datetime, timezone
from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    ValidationError,
    pre_load,
    EXCLUDE,
)

from app.models.enums import InterviewMode, InterviewStatus

_MODE_VALUES = [m.value for m in InterviewMode]
_STATUS_VALUES = [s.value for s in InterviewStatus]


def _strip_all(data: dict) -> dict:
    if not isinstance(data, dict):
        return data
    return {
        k: (v.strip() if v.strip() != "" else None) if isinstance(v, str) else v
        for k, v in data.items()
    }


def _parse_scheduled_at(data: dict) -> dict:
    """Helper to convert interview_date + interview_time into ISO format for scheduled_at."""
    if not isinstance(data, dict):
        return data

    date_str = data.get("interview_date")
    time_str = data.get("interview_time")

    if date_str and time_str:
        d = str(date_str).strip()
        t = str(time_str).strip()
        if len(t) == 5:
            t = f"{t}:00"
        data["scheduled_at"] = f"{d}T{t}Z"

    return data


def _validate_url(url: str):
    if url is not None:
        validator = validate.URL(relative=False, error="Not a valid URL.")
        validator(url)


# ---------------------------------------------------------------------------
# 1. ScheduleInterviewSchema
# ---------------------------------------------------------------------------

class ScheduleInterviewSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    application_id = fields.Int(required=True, validate=validate.Range(min=1))
    mode = fields.Str(
        required=True,
        validate=validate.OneOf(_MODE_VALUES, error=f"mode must be one of: {', '.join(_MODE_VALUES)}."),
    )

    interview_date = fields.Str(load_default=None)
    interview_time = fields.Str(load_default=None)
    scheduled_at = fields.DateTime(load_default=None)

    duration_minutes = fields.Int(load_default=60, validate=validate.Range(min=1, max=1440))
    round_number = fields.Int(load_default=1, validate=validate.Range(min=1))
    round_name = fields.Str(load_default=None, validate=validate.Length(max=150))
    interviewer_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    meeting_link = fields.Str(load_default=None, validate=validate.Length(max=512))
    venue = fields.Str(load_default=None, validate=validate.Length(max=512))

    @pre_load
    def preprocess(self, data, **kwargs):
        data = _strip_all(data)
        return _parse_scheduled_at(data)

    @validates_schema
    def validate_fields(self, data, **kwargs):
        errors = {}

        # 1. Future date validation
        scheduled_at = data.get("scheduled_at")
        if not scheduled_at:
            errors["scheduled_at"] = ["interview_date and interview_time, or scheduled_at is required."]
        else:
            if scheduled_at.tzinfo is None:
                scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)
            if scheduled_at <= datetime.now(timezone.utc):
                errors["interview_date"] = ["Interview date/time must be in the future."]

        # 2. Mode & URL requirements
        mode = data.get("mode")
        meeting_link = data.get("meeting_link")
        venue = data.get("venue")

        if meeting_link:
            try:
                _validate_url(meeting_link)
            except ValidationError as exc:
                errors["meeting_link"] = exc.messages

        if mode == "online" and not meeting_link:
            errors["meeting_link"] = ["meeting_link is required for online interviews."]
        elif mode == "in_person" and not venue:
            errors["venue"] = ["venue is required for in-person interviews."]
        elif mode == "hybrid" and not (meeting_link or venue):
            errors["meeting_link"] = ["meeting_link or venue is required for hybrid interviews."]

        if errors:
            raise ValidationError(errors)


# ---------------------------------------------------------------------------
# 2. UpdateInterviewSchema
# ---------------------------------------------------------------------------

class UpdateInterviewSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    mode = fields.Str(
        load_default=None,
        validate=validate.OneOf(_MODE_VALUES, error=f"mode must be one of: {', '.join(_MODE_VALUES)}."),
    )
    interview_date = fields.Str(load_default=None)
    interview_time = fields.Str(load_default=None)
    scheduled_at = fields.DateTime(load_default=None)

    duration_minutes = fields.Int(load_default=None, validate=validate.Range(min=1, max=1440))
    round_number = fields.Int(load_default=None, validate=validate.Range(min=1))
    round_name = fields.Str(load_default=None, validate=validate.Length(max=150))
    interviewer_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    meeting_link = fields.Str(load_default=None, validate=validate.Length(max=512))
    venue = fields.Str(load_default=None, validate=validate.Length(max=512))

    status = fields.Str(
        load_default=None,
        validate=validate.OneOf(_STATUS_VALUES, error=f"status must be one of: {', '.join(_STATUS_VALUES)}."),
    )
    cancelled_reason = fields.Str(load_default=None)
    score = fields.Float(load_default=None, validate=validate.Range(min=0, max=10))
    feedback = fields.Str(load_default=None)
    internal_notes = fields.Str(load_default=None)
    result = fields.Str(load_default=None)

    @pre_load
    def preprocess(self, data, **kwargs):
        data = _strip_all(data)
        return _parse_scheduled_at(data)

    @validates_schema
    def validate_reschedule(self, data, **kwargs):
        errors = {}
        scheduled_at = data.get("scheduled_at")
        if scheduled_at:
            if scheduled_at.tzinfo is None:
                scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)
            if scheduled_at <= datetime.now(timezone.utc):
                errors["interview_date"] = ["Interview date/time must be in the future."]

        meeting_link = data.get("meeting_link")
        if meeting_link:
            try:
                _validate_url(meeting_link)
            except ValidationError as exc:
                errors["meeting_link"] = exc.messages

        mode = data.get("mode")
        venue = data.get("venue")
        if mode == "online" and not meeting_link:
            errors["meeting_link"] = ["meeting_link is required when updating mode to online."]
        elif mode == "in_person" and not venue:
            errors["venue"] = ["venue is required when updating mode to in_person."]
        elif mode == "hybrid" and not (meeting_link or venue):
            errors["meeting_link"] = ["meeting_link or venue is required when updating mode to hybrid."]

        if errors:
            raise ValidationError(errors)


# ---------------------------------------------------------------------------
# 3. SearchInterviewSchema
# ---------------------------------------------------------------------------

class _PaginationMixin(Schema):
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))


class SearchInterviewSchema(_PaginationMixin):
    class Meta:
        unknown = EXCLUDE

    mode = fields.Str(
        load_default=None,
        validate=validate.OneOf(_MODE_VALUES, error=f"mode must be one of: {', '.join(_MODE_VALUES)}."),
    )
    status = fields.Str(
        load_default=None,
        validate=validate.OneOf(_STATUS_VALUES, error=f"status must be one of: {', '.join(_STATUS_VALUES)}."),
    )

    application_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    student_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    job_id = fields.Int(load_default=None, validate=validate.Range(min=1))
    company_id = fields.Int(load_default=None, validate=validate.Range(min=1))

    search = fields.Str(load_default=None, validate=validate.Length(max=200))
    scheduled_after = fields.DateTime(load_default=None)
    scheduled_before = fields.DateTime(load_default=None)

    sort_by = fields.Str(load_default="newest")

    @pre_load
    def strip_strings(self, data, **kwargs):
        return _strip_all(data)


# ---------------------------------------------------------------------------
# 4. InterviewResponseSchema & InterviewListSchema
# ---------------------------------------------------------------------------

class InterviewResponseSchema(Schema):
    id = fields.Int()
    application_id = fields.Int()
    student_id = fields.Int()
    job_id = fields.Int()
    interviewer_id = fields.Int(allow_none=True)

    round_number = fields.Int()
    round_name = fields.Str(allow_none=True)
    mode = fields.Str()
    status = fields.Str()

    scheduled_at = fields.DateTime()
    duration_minutes = fields.Int(allow_none=True)
    meeting_link = fields.Str(allow_none=True)
    venue = fields.Str(allow_none=True)

    completed_at = fields.DateTime(allow_none=True)
    score = fields.Float(allow_none=True)
    feedback = fields.Str(allow_none=True)
    internal_notes = fields.Str(allow_none=True)
    result = fields.Str(allow_none=True)

    reminder_sent = fields.Bool()
    cancelled_reason = fields.Str(allow_none=True)

    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class InterviewListSchema(Schema):
    items = fields.List(fields.Nested(InterviewResponseSchema))
    total = fields.Int()
    page = fields.Int()
    per_page = fields.Int()
    pages = fields.Int()
