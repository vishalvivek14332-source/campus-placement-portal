"""
Notification model — in-app alerts delivered to a User.

Every meaningful event in the placement lifecycle (application update,
interview scheduled, offer released, etc.) creates a Notification row
for the target user.  The read/unread state and a generic metadata JSON
column give the frontend full flexibility to render richly typed alerts.
"""

import json

from app.extensions import db
from app.models.mixins import TimestampMixin
from app.models.enums import NotificationType


class Notification(TimestampMixin, db.Model):
    __tablename__ = "notifications"

    # ------------------------------------------------------------------ #
    # Primary Key                                                          #
    # ------------------------------------------------------------------ #
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # ------------------------------------------------------------------ #
    # Recipient                                                            #
    # ------------------------------------------------------------------ #
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Content                                                              #
    # ------------------------------------------------------------------ #
    type = db.Column(
        db.Enum(NotificationType),
        nullable=False,
        default=NotificationType.GENERAL,
        index=True,
    )
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)

    # ------------------------------------------------------------------ #
    # Deep-Link References (all optional)                                  #
    # ------------------------------------------------------------------ #
    # Generic reference to a related entity (e.g. job_id, application_id)
    reference_id = db.Column(db.Integer, nullable=True)
    reference_type = db.Column(db.String(50), nullable=True)  # e.g. "application", "job"

    # Flexible JSON payload for frontend to build rich notifications
    # e.g. {"company_name": "Google", "job_title": "SWE", "status": "shortlisted"}
    _metadata = db.Column("metadata", db.Text, nullable=True)

    # ------------------------------------------------------------------ #
    # State                                                                #
    # ------------------------------------------------------------------ #
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    read_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # ------------------------------------------------------------------ #
    # Relationships                                                        #
    # ------------------------------------------------------------------ #
    user = db.relationship("User", back_populates="notifications")

    # ------------------------------------------------------------------ #
    # Table Constraints / Indexes                                          #
    # ------------------------------------------------------------------ #
    __table_args__ = (
        db.Index("ix_notifications_user_read", "user_id", "is_read"),
        db.Index("ix_notifications_user_type", "user_id", "type"),
    )

    # ------------------------------------------------------------------ #
    # Metadata JSON Helpers                                                #
    # ------------------------------------------------------------------ #
    @property
    def meta_data(self) -> dict:
        if not self._metadata:
            return {}
        try:
            return json.loads(self._metadata)
        except (ValueError, TypeError):
            return {}

    @meta_data.setter
    def meta_data(self, value: dict) -> None:
        self._metadata = json.dumps(value) if value else None

    # ------------------------------------------------------------------ #
    # Mark-Read Helper                                                     #
    # ------------------------------------------------------------------ #
    def mark_as_read(self) -> None:
        """Set is_read = True and record the timestamp."""
        from datetime import datetime, timezone

        if not self.is_read:
            self.is_read = True
            self.read_at = datetime.now(timezone.utc)

    # ------------------------------------------------------------------ #
    # Factory Class Methods                                                #
    # ------------------------------------------------------------------ #
    @classmethod
    def create_for_application_update(
        cls,
        user_id: int,
        application_id: int,
        job_title: str,
        company_name: str,
        new_status: str,
    ) -> "Notification":
        n = cls(
            user_id=user_id,
            type=NotificationType.APPLICATION_UPDATE,
            title="Application Status Updated",
            message=(
                f"Your application for '{job_title}' at {company_name} "
                f"has been updated to: {new_status.replace('_', ' ').title()}."
            ),
            reference_id=application_id,
            reference_type="application",
        )
        n.meta_data = {
            "application_id": application_id,
            "job_title": job_title,
            "company_name": company_name,
            "status": new_status,
        }
        return n

    @classmethod
    def create_for_interview(
        cls,
        user_id: int,
        interview_id: int,
        job_title: str,
        company_name: str,
        scheduled_at: str,
        round_name: str | None = None,
    ) -> "Notification":
        round_label = f" ({round_name})" if round_name else ""
        n = cls(
            user_id=user_id,
            type=NotificationType.INTERVIEW_SCHEDULED,
            title=f"Interview Scheduled{round_label}",
            message=(
                f"An interview for '{job_title}' at {company_name} has been "
                f"scheduled on {scheduled_at}."
            ),
            reference_id=interview_id,
            reference_type="interview",
        )
        n.meta_data = {
            "interview_id": interview_id,
            "job_title": job_title,
            "company_name": company_name,
            "scheduled_at": scheduled_at,
            "round_name": round_name,
        }
        return n

    @classmethod
    def create_for_new_job(
        cls,
        user_id: int,
        job_id: int,
        job_title: str,
        company_name: str,
    ) -> "Notification":
        n = cls(
            user_id=user_id,
            type=NotificationType.JOB_POSTED,
            title="New Job Posted",
            message=f"{company_name} has posted a new opportunity: '{job_title}'.",
            reference_id=job_id,
            reference_type="job",
        )
        n.meta_data = {
            "job_id": job_id,
            "job_title": job_title,
            "company_name": company_name,
        }
        return n

    # ------------------------------------------------------------------ #
    # Serialization Helper                                                 #
    # ------------------------------------------------------------------ #
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "type": self.type.value,
            "title": self.title,
            "message": self.message,
            "reference_id": self.reference_id,
            "reference_type": self.reference_type,
            "metadata": self.meta_data,
            "is_read": self.is_read,
            "read_at": self.read_at.isoformat() if self.read_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    # ------------------------------------------------------------------ #
    # Dunder                                                               #
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return (
            f"<Notification id={self.id} user_id={self.user_id} "
            f"type={self.type.value} read={self.is_read}>"
        )
