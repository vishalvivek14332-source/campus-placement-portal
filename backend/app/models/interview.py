"""
Interview model — a single interview round linked to an Application.

A placement process may have multiple rounds (technical, HR, managerial).
Each Interview row represents one round and captures scheduling details,
mode, outcome, and interviewer feedback.
"""

from app.extensions import db
from app.models.mixins import TimestampMixin
from app.models.enums import InterviewMode, InterviewStatus


class Interview(TimestampMixin, db.Model):
    __tablename__ = "interviews"

    # ------------------------------------------------------------------ #
    # Primary Key                                                          #
    # ------------------------------------------------------------------ #
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # ------------------------------------------------------------------ #
    # Foreign Keys                                                         #
    # ------------------------------------------------------------------ #
    application_id = db.Column(
        db.Integer,
        db.ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id = db.Column(
        db.Integer,
        db.ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Interviewer is an internal user (company recruiter or admin)
    interviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ------------------------------------------------------------------ #
    # Round Details                                                        #
    # ------------------------------------------------------------------ #
    round_number = db.Column(db.Integer, nullable=False, default=1)
    round_name = db.Column(db.String(150), nullable=True)   # e.g. "Technical Round 1"
    mode = db.Column(
        db.Enum(InterviewMode),
        nullable=False,
        default=InterviewMode.ONLINE,
    )
    status = db.Column(
        db.Enum(InterviewStatus),
        nullable=False,
        default=InterviewStatus.SCHEDULED,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Scheduling                                                           #
    # ------------------------------------------------------------------ #
    scheduled_at = db.Column(db.DateTime(timezone=True), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=True)    # expected duration
    # Online interview link (Google Meet, Zoom, etc.)
    meeting_link = db.Column(db.String(512), nullable=True)
    # Physical venue for in-person rounds
    venue = db.Column(db.String(512), nullable=True)

    # ------------------------------------------------------------------ #
    # Outcome & Feedback                                                   #
    # ------------------------------------------------------------------ #
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    # Score out of 10 given by interviewer
    score = db.Column(db.Numeric(4, 2), nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    # Private notes visible only to admin/company
    internal_notes = db.Column(db.Text, nullable=True)
    result = db.Column(db.String(50), nullable=True)   # e.g. "pass", "fail", "hold"

    # ------------------------------------------------------------------ #
    # Notifications / Reminders                                            #
    # ------------------------------------------------------------------ #
    reminder_sent = db.Column(db.Boolean, nullable=False, default=False)
    cancelled_reason = db.Column(db.Text, nullable=True)

    # ------------------------------------------------------------------ #
    # Relationships                                                        #
    # ------------------------------------------------------------------ #
    application = db.relationship("Application", back_populates="interviews")
    student = db.relationship("Student", back_populates="interviews")
    job = db.relationship("Job", back_populates="interviews")
    interviewer = db.relationship("User", foreign_keys=[interviewer_id], lazy="select")

    # ------------------------------------------------------------------ #
    # Table Constraints                                                    #
    # ------------------------------------------------------------------ #
    __table_args__ = (
        db.Index("ix_interviews_application_round", "application_id", "round_number"),
        db.CheckConstraint("round_number >= 1", name="ck_interviews_round_positive"),
        db.CheckConstraint(
            "score IS NULL OR (score >= 0 AND score <= 10)",
            name="ck_interviews_score_range",
        ),
        db.CheckConstraint(
            "duration_minutes IS NULL OR duration_minutes > 0",
            name="ck_interviews_duration_positive",
        ),
    )

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #
    @property
    def is_online(self) -> bool:
        return self.mode == InterviewMode.ONLINE

    @property
    def is_completed(self) -> bool:
        return self.status == InterviewStatus.COMPLETED

    @property
    def location_detail(self) -> str | None:
        """Return the most relevant location string for display."""
        if self.mode == InterviewMode.ONLINE:
            return self.meeting_link
        return self.venue

    # ------------------------------------------------------------------ #
    # Serialization Helper                                                 #
    # ------------------------------------------------------------------ #
    def to_dict(
        self,
        include_student: bool = False,
        include_job: bool = False,
    ) -> dict:
        data = {
            "id": self.id,
            "application_id": self.application_id,
            "student_id": self.student_id,
            "job_id": self.job_id,
            "interviewer_id": self.interviewer_id,
            "round_number": self.round_number,
            "round_name": self.round_name,
            "mode": self.mode.value,
            "status": self.status.value,
            "scheduled_at": self.scheduled_at.isoformat(),
            "duration_minutes": self.duration_minutes,
            "meeting_link": self.meeting_link,
            "venue": self.venue,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "score": float(self.score) if self.score is not None else None,
            "feedback": self.feedback,
            "result": self.result,
            "reminder_sent": self.reminder_sent,
            "cancelled_reason": self.cancelled_reason,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_student and self.student:
            data["student"] = self.student.to_dict()
        if include_job and self.job:
            data["job"] = self.job.to_dict()
        return data

    # ------------------------------------------------------------------ #
    # Dunder                                                               #
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return (
            f"<Interview id={self.id} round={self.round_number} "
            f"app_id={self.application_id} status={self.status.value} "
            f"scheduled_at={self.scheduled_at.isoformat()}>"
        )
