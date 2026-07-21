"""
Company model — extended profile for users with role = 'company'.

One Company row exists for every User whose role is UserRole.COMPANY.
The Company owns Job postings and is the other party on Applications /
Interviews.
"""

from app.extensions import db
from app.models.mixins import TimestampMixin, SoftDeleteMixin


class Company(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "companies"

    # ------------------------------------------------------------------ #
    # Primary Key                                                          #
    # ------------------------------------------------------------------ #
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # ------------------------------------------------------------------ #
    # Foreign Key → User                                                   #
    # ------------------------------------------------------------------ #
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Company Identity                                                     #
    # ------------------------------------------------------------------ #
    name = db.Column(db.String(255), nullable=False, index=True)
    legal_name = db.Column(db.String(255), nullable=True)
    website = db.Column(db.String(512), nullable=True)
    logo_url = db.Column(db.String(512), nullable=True)
    description = db.Column(db.Text, nullable=True)
    industry = db.Column(db.String(150), nullable=True, index=True)

    # ------------------------------------------------------------------ #
    # Location & Contact                                                   #
    # ------------------------------------------------------------------ #
    headquarters = db.Column(db.String(255), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    country = db.Column(db.String(100), nullable=True, default="India")
    hr_name = db.Column(db.String(150), nullable=True)
    hr_email = db.Column(db.String(255), nullable=True)
    hr_phone = db.Column(db.String(20), nullable=True)

    # ------------------------------------------------------------------ #
    # Company Metadata                                                     #
    # ------------------------------------------------------------------ #
    company_size = db.Column(db.String(50), nullable=True)   # e.g. "1000-5000"
    founded_year = db.Column(db.Integer, nullable=True)
    linkedin_url = db.Column(db.String(512), nullable=True)

    # ------------------------------------------------------------------ #
    # Portal Status                                                        #
    # ------------------------------------------------------------------ #
    is_verified = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    # ------------------------------------------------------------------ #
    # Relationships                                                        #
    # ------------------------------------------------------------------ #
    user = db.relationship("User", back_populates="company_profile")

    jobs = db.relationship(
        "Job",
        back_populates="company",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Job.created_at.desc()",
    )

    # ------------------------------------------------------------------ #
    # Computed Properties                                                  #
    # ------------------------------------------------------------------ #
    @property
    def active_jobs_count(self):
        from app.models.enums import JobStatus
        return self.jobs.filter_by(status=JobStatus.OPEN).count()

    # ------------------------------------------------------------------ #
    # Serialization Helper                                                 #
    # ------------------------------------------------------------------ #
    def to_dict(self, include_user: bool = False) -> dict:
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "legal_name": self.legal_name,
            "website": self.website,
            "logo_url": self.logo_url,
            "description": self.description,
            "industry": self.industry,
            "headquarters": self.headquarters,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "country": self.country,
            "hr_name": self.hr_name,
            "hr_email": self.hr_email,
            "hr_phone": self.hr_phone,
            "company_size": self.company_size,
            "founded_year": self.founded_year,
            "linkedin_url": self.linkedin_url,
            "is_verified": self.is_verified,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_user and self.user:
            data["user"] = self.user.to_dict()
        return data

    # ------------------------------------------------------------------ #
    # Dunder                                                               #
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return (
            f"<Company id={self.id} name={self.name!r} "
            f"industry={self.industry!r} verified={self.is_verified}>"
        )
