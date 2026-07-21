"""
Student model — extended profile for users with role = 'student'.

One Student row exists for every User whose role is UserRole.STUDENT.
Academic records, skills, and placement eligibility all live here.
"""

import json

from app.extensions import db
from app.models.mixins import TimestampMixin


class Student(TimestampMixin, db.Model):
    __tablename__ = "students"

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
    # Academic Information                                                 #
    # ------------------------------------------------------------------ #
    roll_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    department = db.Column(db.String(150), nullable=False)
    degree = db.Column(db.String(100), nullable=False)        # e.g. "B.Tech", "M.Sc"
    specialization = db.Column(db.String(150), nullable=True) # e.g. "Computer Science"
    batch_year = db.Column(db.Integer, nullable=False)         # graduation year
    cgpa = db.Column(db.Numeric(4, 2), nullable=True)         # e.g. 8.75
    backlogs = db.Column(db.Integer, nullable=False, default=0)
    tenth_percentage = db.Column(db.Numeric(5, 2), nullable=True)
    twelfth_percentage = db.Column(db.Numeric(5, 2), nullable=True)

    # ------------------------------------------------------------------ #
    # Personal / Contact Details                                           #
    # ------------------------------------------------------------------ #
    date_of_birth = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    pincode = db.Column(db.String(10), nullable=True)

    # ------------------------------------------------------------------ #
    # Career & Skills                                                      #
    # ------------------------------------------------------------------ #
    resume_url = db.Column(db.String(512), nullable=True)
    linkedin_url = db.Column(db.String(512), nullable=True)
    github_url = db.Column(db.String(512), nullable=True)
    portfolio_url = db.Column(db.String(512), nullable=True)
    # Stored as a comma-separated string; normalise to a list via properties
    skills = db.Column(db.Text, nullable=True)
    about = db.Column(db.Text, nullable=True)
    # Projects stored as a JSON array in TEXT — accessed via projects_list property
    _projects = db.Column("projects", db.Text, nullable=True)

    # ------------------------------------------------------------------ #
    # Placement Eligibility                                                #
    # ------------------------------------------------------------------ #
    is_placed = db.Column(db.Boolean, nullable=False, default=False)
    is_eligible = db.Column(db.Boolean, nullable=False, default=True)

    # ------------------------------------------------------------------ #
    # Relationships                                                        #
    # ------------------------------------------------------------------ #
    user = db.relationship("User", back_populates="student_profile")

    applications = db.relationship(
        "Application",
        back_populates="student",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Application.created_at.desc()",
    )

    interviews = db.relationship(
        "Interview",
        back_populates="student",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Interview.scheduled_at.desc()",
    )

    # ------------------------------------------------------------------ #
    # Table Constraints                                                    #
    # ------------------------------------------------------------------ #
    __table_args__ = (
        db.Index("ix_students_batch_dept", "batch_year", "department"),
        db.CheckConstraint("cgpa >= 0 AND cgpa <= 10", name="ck_students_cgpa_range"),
        db.CheckConstraint("backlogs >= 0", name="ck_students_backlogs_non_negative"),
    )

    # ------------------------------------------------------------------ #
    # Skills Helper                                                        #
    # ------------------------------------------------------------------ #
    @property
    def skills_list(self) -> list[str]:
        """Return skills as a Python list (empty list when none set)."""
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    @skills_list.setter
    def skills_list(self, value: list[str]) -> None:
        """Accept a list of skill strings and persist as CSV."""
        self.skills = ", ".join(v.strip() for v in value if v.strip())

    # ------------------------------------------------------------------ #
    # Projects Helper                                                      #
    # ------------------------------------------------------------------ #
    @property
    def projects_list(self) -> list:
        """Return projects as a Python list of dicts (empty list when none set)."""
        if not self._projects:
            return []
        try:
            return json.loads(self._projects)
        except (ValueError, TypeError):
            return []

    @projects_list.setter
    def projects_list(self, value: list) -> None:
        """Accept a list of project dicts and persist as JSON."""
        if value:
            import datetime
            cleaned_value = []
            for project in value:
                cleaned_project = {}
                for k, v in project.items():
                    if isinstance(v, (datetime.date, datetime.datetime)):
                        cleaned_project[k] = v.isoformat()
                    else:
                        cleaned_project[k] = v
                cleaned_value.append(cleaned_project)
            self._projects = json.dumps(cleaned_value)
        else:
            self._projects = None

    # ------------------------------------------------------------------ #
    # Serialization Helper                                                 #
    # ------------------------------------------------------------------ #
    def to_dict(self, include_user: bool = False) -> dict:
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "roll_number": self.roll_number,
            "department": self.department,
            "degree": self.degree,
            "specialization": self.specialization,
            "batch_year": self.batch_year,
            "cgpa": float(self.cgpa) if self.cgpa is not None else None,
            "backlogs": self.backlogs,
            "tenth_percentage": float(self.tenth_percentage) if self.tenth_percentage else None,
            "twelfth_percentage": float(self.twelfth_percentage) if self.twelfth_percentage else None,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "gender": self.gender,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "pincode": self.pincode,
            "resume_url": self.resume_url,
            "linkedin_url": self.linkedin_url,
            "github_url": self.github_url,
            "portfolio_url": self.portfolio_url,
            "skills": self.skills_list,
            "about": self.about,
            "projects": self.projects_list,
            "is_placed": self.is_placed,
            "is_eligible": self.is_eligible,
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
            f"<Student id={self.id} roll={self.roll_number!r} "
            f"dept={self.department!r} batch={self.batch_year}>"
        )
