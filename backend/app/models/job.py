"""
Job model — a placement opportunity posted by a Company.

Holds full eligibility criteria (min CGPA, allowed batches, etc.) so that
the application layer can enforce and display eligibility checks without
storing them elsewhere.
"""

from app.extensions import db
from app.models.mixins import TimestampMixin, SoftDeleteMixin
from app.models.enums import JobType, JobStatus


class Job(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "jobs"

    # ------------------------------------------------------------------ #
    # Primary Key                                                          #
    # ------------------------------------------------------------------ #
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # ------------------------------------------------------------------ #
    # Foreign Key → Company                                                #
    # ------------------------------------------------------------------ #
    company_id = db.Column(
        db.Integer,
        db.ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Posted by (User record of the company recruiter)                    #
    # ------------------------------------------------------------------ #
    posted_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ------------------------------------------------------------------ #
    # Job Details                                                          #
    # ------------------------------------------------------------------ #
    title = db.Column(db.String(255), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    responsibilities = db.Column(db.Text, nullable=True)
    requirements = db.Column(db.Text, nullable=True)
    job_type = db.Column(
        db.Enum(JobType),
        nullable=False,
        default=JobType.FULL_TIME,
        index=True,
    )
    status = db.Column(
        db.Enum(JobStatus),
        nullable=False,
        default=JobStatus.DRAFT,
        index=True,
    )
    location = db.Column(db.String(255), nullable=True)
    is_remote = db.Column(db.Boolean, nullable=False, default=False)

    # ------------------------------------------------------------------ #
    # Compensation                                                         #
    # ------------------------------------------------------------------ #
    ctc_min = db.Column(db.Numeric(12, 2), nullable=True)   # annual in INR
    ctc_max = db.Column(db.Numeric(12, 2), nullable=True)
    stipend = db.Column(db.Numeric(10, 2), nullable=True)    # monthly, for internships

    # ------------------------------------------------------------------ #
    # Eligibility Criteria                                                 #
    # ------------------------------------------------------------------ #
    min_cgpa = db.Column(db.Numeric(4, 2), nullable=True)
    max_backlogs = db.Column(db.Integer, nullable=False, default=0)
    # Comma-separated allowed batch years e.g. "2025,2026"
    eligible_batches = db.Column(db.String(100), nullable=True)
    # Comma-separated departments e.g. "CSE,ECE,IT"
    eligible_departments = db.Column(db.Text, nullable=True)
    # Comma-separated degrees e.g. "B.Tech,B.E"
    eligible_degrees = db.Column(db.String(255), nullable=True)
    # Comma-separated required skills e.g. "Python,Flask,SQL"
    required_skills = db.Column(db.Text, nullable=True)

    # ------------------------------------------------------------------ #
    # Dates & Slots                                                        #
    # ------------------------------------------------------------------ #
    application_deadline = db.Column(db.DateTime(timezone=True), nullable=True)
    expected_joining_date = db.Column(db.Date, nullable=True)
    openings = db.Column(db.Integer, nullable=True)          # number of seats

    # ------------------------------------------------------------------ #
    # Relationships                                                        #
    # ------------------------------------------------------------------ #
    company = db.relationship("Company", back_populates="jobs")

    posted_by = db.relationship(
        "User",
        foreign_keys=[posted_by_id],
        lazy="select",
    )

    applications = db.relationship(
        "Application",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Application.created_at.desc()",
    )

    interviews = db.relationship(
        "Interview",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Interview.scheduled_at.desc()",
    )

    # ------------------------------------------------------------------ #
    # Table Constraints                                                    #
    # ------------------------------------------------------------------ #
    __table_args__ = (
        db.Index("ix_jobs_company_status", "company_id", "status"),
        db.CheckConstraint(
            "ctc_min IS NULL OR ctc_max IS NULL OR ctc_min <= ctc_max",
            name="ck_jobs_ctc_range",
        ),
        db.CheckConstraint("openings IS NULL OR openings > 0", name="ck_jobs_openings_positive"),
    )

    # ------------------------------------------------------------------ #
    # Eligibility List Helpers                                             #
    # ------------------------------------------------------------------ #
    @property
    def eligible_batches_list(self) -> list[int]:
        if not self.eligible_batches:
            return []
        return [int(b.strip()) for b in self.eligible_batches.split(",") if b.strip().isdigit()]

    @eligible_batches_list.setter
    def eligible_batches_list(self, value: list[int]) -> None:
        self.eligible_batches = ",".join(str(v) for v in value)

    @property
    def eligible_departments_list(self) -> list[str]:
        if not self.eligible_departments:
            return []
        return [d.strip() for d in self.eligible_departments.split(",") if d.strip()]

    @eligible_departments_list.setter
    def eligible_departments_list(self, value: list[str]) -> None:
        self.eligible_departments = ",".join(v.strip() for v in value)

    @property
    def eligible_degrees_list(self) -> list[str]:
        if not self.eligible_degrees:
            return []
        return [d.strip() for d in self.eligible_degrees.split(",") if d.strip()]

    @eligible_degrees_list.setter
    def eligible_degrees_list(self, value: list[str]) -> None:
        self.eligible_degrees = ",".join(v.strip() for v in value)

    @property
    def required_skills_list(self) -> list:
        if not self.required_skills:
            return []
        return [s.strip() for s in self.required_skills.split(",") if s.strip()]

    @required_skills_list.setter
    def required_skills_list(self, value: list) -> None:
        self.required_skills = ",".join(v.strip() for v in value) if value else None


    # ------------------------------------------------------------------ #
    # Eligibility Check Helper                                             #
    # ------------------------------------------------------------------ #
    def is_student_eligible(self, student) -> tuple[bool, list[str]]:
        """
        Return (is_eligible: bool, reasons: list[str]).

        Reasons list is empty when eligible; contains human-readable
        failure messages when ineligible.
        """
        reasons = []

        if self.min_cgpa is not None and student.cgpa is not None:
            if float(student.cgpa) < float(self.min_cgpa):
                reasons.append(
                    f"CGPA {student.cgpa} is below minimum {self.min_cgpa}."
                )

        if student.backlogs > self.max_backlogs:
            reasons.append(
                f"Student has {student.backlogs} backlog(s); maximum allowed is {self.max_backlogs}."
            )

        batches = self.eligible_batches_list
        if batches and student.batch_year not in batches:
            reasons.append(
                f"Batch {student.batch_year} is not in eligible batches: {batches}."
            )

        depts = self.eligible_departments_list
        if depts and student.department not in depts:
            reasons.append(
                f"Department '{student.department}' is not eligible for this role."
            )

        degrees = self.eligible_degrees_list
        if degrees and student.degree not in degrees:
            reasons.append(
                f"Degree '{student.degree}' is not eligible for this role."
            )

        if not student.is_eligible:
            reasons.append("Student has been marked ineligible for placements.")

        return (len(reasons) == 0, reasons)

    # ------------------------------------------------------------------ #
    # Serialization Helper                                                 #
    # ------------------------------------------------------------------ #
    def to_dict(self, include_company: bool = False) -> dict:
        data = {
            "id": self.id,
            "company_id": self.company_id,
            "posted_by_id": self.posted_by_id,
            "title": self.title,
            "description": self.description,
            "responsibilities": self.responsibilities,
            "requirements": self.requirements,
            "job_type": self.job_type.value,
            "status": self.status.value,
            "location": self.location,
            "is_remote": self.is_remote,
            "ctc_min": float(self.ctc_min) if self.ctc_min is not None else None,
            "ctc_max": float(self.ctc_max) if self.ctc_max is not None else None,
            "stipend": float(self.stipend) if self.stipend is not None else None,
            "min_cgpa": float(self.min_cgpa) if self.min_cgpa is not None else None,
            "max_backlogs": self.max_backlogs,
            "eligible_batches": self.eligible_batches_list,
            "eligible_departments": self.eligible_departments_list,
            "eligible_degrees": self.eligible_degrees_list,
            "required_skills": self.required_skills_list,
            "application_deadline": (
                self.application_deadline.isoformat()
                if self.application_deadline else None
            ),
            "expected_joining_date": (
                self.expected_joining_date.isoformat()
                if self.expected_joining_date else None
            ),
            "openings": self.openings,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_company and self.company:
            data["company"] = self.company.to_dict()
        return data

    # ------------------------------------------------------------------ #
    # Dunder                                                               #
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return (
            f"<Job id={self.id} title={self.title!r} "
            f"company_id={self.company_id} status={self.status.value}>"
        )
