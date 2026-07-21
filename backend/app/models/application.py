"""
Application model — tracks a single Student → Job application.

The status column drives the entire placement lifecycle from APPLIED
through to SELECTED or REJECTED.  Status history is captured via a
dedicated ApplicationStatusHistory child table so the full audit trail
is preserved.
"""

from app.extensions import db
from app.models.mixins import TimestampMixin
from app.models.enums import ApplicationStatus


class Application(TimestampMixin, db.Model):
    __tablename__ = "applications"

    # ------------------------------------------------------------------ #
    # Primary Key                                                          #
    # ------------------------------------------------------------------ #
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # ------------------------------------------------------------------ #
    # Foreign Keys                                                         #
    # ------------------------------------------------------------------ #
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

    # ------------------------------------------------------------------ #
    # Status                                                               #
    # ------------------------------------------------------------------ #
    status = db.Column(
        db.Enum(ApplicationStatus),
        nullable=False,
        default=ApplicationStatus.APPLIED,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Application Content                                                  #
    # ------------------------------------------------------------------ #
    cover_letter = db.Column(db.Text, nullable=True)
    # Snapshot of resume URL at application time (student may update later)
    resume_url = db.Column(db.String(512), nullable=True)

    # ------------------------------------------------------------------ #
    # Reviewer / Decision Fields                                           #
    # ------------------------------------------------------------------ #
    # Admin / company user who last updated the status
    reviewed_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewer_notes = db.Column(db.Text, nullable=True)

    # Timestamps of key lifecycle events (denormalised for fast queries)
    shortlisted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    selected_at = db.Column(db.DateTime(timezone=True), nullable=True)
    rejected_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # ------------------------------------------------------------------ #
    # Offer Details (populated when status → SELECTED)                    #
    # ------------------------------------------------------------------ #
    offer_ctc = db.Column(db.Numeric(12, 2), nullable=True)
    offer_letter_url = db.Column(db.String(512), nullable=True)
    joining_date = db.Column(db.Date, nullable=True)

    # ------------------------------------------------------------------ #
    # Relationships                                                        #
    # ------------------------------------------------------------------ #
    student = db.relationship("Student", back_populates="applications")
    job = db.relationship("Job", back_populates="applications")

    reviewed_by = db.relationship(
        "User",
        foreign_keys=[reviewed_by_id],
        lazy="select",
    )

    interviews = db.relationship(
        "Interview",
        back_populates="application",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Interview.scheduled_at.asc()",
    )

    status_history = db.relationship(
        "ApplicationStatusHistory",
        back_populates="application",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="ApplicationStatusHistory.changed_at.asc()",
    )

    # ------------------------------------------------------------------ #
    # Table Constraints                                                    #
    # ------------------------------------------------------------------ #
    __table_args__ = (
        # A student can only apply once per job
        db.UniqueConstraint("student_id", "job_id", name="uq_applications_student_job"),
        db.Index("ix_applications_student_status", "student_id", "status"),
        db.Index("ix_applications_job_status", "job_id", "status"),
    )

    # ------------------------------------------------------------------ #
    # Status Transition Helper                                             #
    # ------------------------------------------------------------------ #
    # Valid forward transitions (enforced at service layer using this map)
    VALID_TRANSITIONS: dict[ApplicationStatus, set] = {
        ApplicationStatus.APPLIED: {
            ApplicationStatus.UNDER_REVIEW,
            ApplicationStatus.REJECTED,
        },
        ApplicationStatus.UNDER_REVIEW: {
            ApplicationStatus.SHORTLISTED,
            ApplicationStatus.REJECTED,
        },
        ApplicationStatus.SHORTLISTED: {
            ApplicationStatus.INTERVIEW_SCHEDULED,
            ApplicationStatus.REJECTED,
        },
        ApplicationStatus.INTERVIEW_SCHEDULED: {
            ApplicationStatus.SELECTED,
            ApplicationStatus.REJECTED,
        },
        ApplicationStatus.SELECTED: set(),
        ApplicationStatus.REJECTED: set(),
    }

    def can_transition_to(self, new_status: ApplicationStatus) -> bool:
        """Return True if transitioning to *new_status* is allowed."""
        return new_status in self.VALID_TRANSITIONS.get(self.status, set())

    def transition_to(self, new_status: ApplicationStatus, changed_by_id: int | None = None, notes: str | None = None) -> "ApplicationStatusHistory":
        """
        Perform a status transition and append a history record.

        Raises ValueError if the transition is not permitted.
        Returns the new ApplicationStatusHistory entry (not yet flushed).
        """
        from datetime import datetime, timezone

        if not self.can_transition_to(new_status):
            raise ValueError(
                f"Cannot transition application from "
                f"'{self.status.value}' to '{new_status.value}'."
            )

        previous = self.status
        self.status = new_status

        now = datetime.now(timezone.utc)
        if new_status == ApplicationStatus.SHORTLISTED:
            self.shortlisted_at = now
        elif new_status == ApplicationStatus.SELECTED:
            self.selected_at = now
        elif new_status == ApplicationStatus.REJECTED:
            self.rejected_at = now

        history = ApplicationStatusHistory(
            application=self,
            from_status=previous,
            to_status=new_status,
            changed_by_id=changed_by_id,
            notes=notes,
        )
        db.session.add(history)
        return history

    # ------------------------------------------------------------------ #
    # Serialization Helper                                                 #
    # ------------------------------------------------------------------ #
    def to_dict(self, include_student: bool = False, include_job: bool = False) -> dict:
        data = {
            "id": self.id,
            "student_id": self.student_id,
            "job_id": self.job_id,
            "status": self.status.value,
            "cover_letter": self.cover_letter,
            "resume_url": self.resume_url,
            "reviewed_by_id": self.reviewed_by_id,
            "reviewer_notes": self.reviewer_notes,
            "shortlisted_at": self.shortlisted_at.isoformat() if self.shortlisted_at else None,
            "selected_at": self.selected_at.isoformat() if self.selected_at else None,
            "rejected_at": self.rejected_at.isoformat() if self.rejected_at else None,
            "offer_ctc": float(self.offer_ctc) if self.offer_ctc else None,
            "offer_letter_url": self.offer_letter_url,
            "joining_date": self.joining_date.isoformat() if self.joining_date else None,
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
            f"<Application id={self.id} student_id={self.student_id} "
            f"job_id={self.job_id} status={self.status.value}>"
        )


# ---------------------------------------------------------------------------
# ApplicationStatusHistory — audit trail of every status change
# ---------------------------------------------------------------------------

class ApplicationStatusHistory(db.Model):
    __tablename__ = "application_status_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    application_id = db.Column(
        db.Integer,
        db.ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_status = db.Column(db.Enum(ApplicationStatus), nullable=True)
    to_status = db.Column(db.Enum(ApplicationStatus), nullable=False)

    changed_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes = db.Column(db.Text, nullable=True)
    changed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: __import__("datetime").datetime.now(__import__("datetime").timezone.utc),
    )

    # Relationships
    application = db.relationship("Application", back_populates="status_history")
    changed_by = db.relationship("User", foreign_keys=[changed_by_id], lazy="select")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "application_id": self.application_id,
            "from_status": self.from_status.value if self.from_status else None,
            "to_status": self.to_status.value,
            "changed_by_id": self.changed_by_id,
            "notes": self.notes,
            "changed_at": self.changed_at.isoformat(),
        }

    def __repr__(self) -> str:
        return (
            f"<ApplicationStatusHistory id={self.id} "
            f"app_id={self.application_id} "
            f"{self.from_status.value if self.from_status else 'None'}"
            f"→{self.to_status.value}>"
        )
