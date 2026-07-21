"""
User model — the central authentication entity.

Every actor in the system (student, company recruiter, admin) owns exactly
one User row.  Role-specific profile data lives in the Student / Company
child tables linked via a one-to-one relationship.
"""

import bcrypt

from app.extensions import db
from app.models.mixins import TimestampMixin, SoftDeleteMixin
from app.models.enums import UserRole


class User(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "users"

    # ------------------------------------------------------------------ #
    # Primary Key                                                          #
    # ------------------------------------------------------------------ #
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # ------------------------------------------------------------------ #
    # Identity & Auth                                                      #
    # ------------------------------------------------------------------ #
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.Enum(UserRole),
        nullable=False,
        default=UserRole.STUDENT,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Basic Profile                                                        #
    # ------------------------------------------------------------------ #
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    profile_picture_url = db.Column(db.String(512), nullable=True)

    # ------------------------------------------------------------------ #
    # Account Status                                                       #
    # ------------------------------------------------------------------ #
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_verified = db.Column(db.Boolean, nullable=False, default=False)
    last_login_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # ------------------------------------------------------------------ #
    # Relationships                                                        #
    # ------------------------------------------------------------------ #
    # One-to-one: a student-role user has a Student profile
    student_profile = db.relationship(
        "Student",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="select",
    )

    # One-to-one: a company-role user has a Company profile
    company_profile = db.relationship(
        "Company",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="select",
    )

    # Notifications sent to this user
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Notification.created_at.desc()",
    )

    # ------------------------------------------------------------------ #
    # Table Constraints                                                    #
    # ------------------------------------------------------------------ #
    __table_args__ = (
        db.Index("ix_users_email_role", "email", "role"),
    )

    # ------------------------------------------------------------------ #
    # Password Helpers                                                     #
    # ------------------------------------------------------------------ #
    def set_password(self, raw_password: str) -> None:
        """Hash *raw_password* with bcrypt and store the digest."""
        if not raw_password or len(raw_password) < 8:
            raise ValueError("Password must be at least 8 characters.")
        salt = bcrypt.gensalt(rounds=12)
        self.password_hash = bcrypt.hashpw(
            raw_password.encode("utf-8"), salt
        ).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        """Return True if *raw_password* matches the stored hash."""
        if not self.password_hash:
            return False
        return bcrypt.checkpw(
            raw_password.encode("utf-8"),
            self.password_hash.encode("utf-8"),
        )

    # ------------------------------------------------------------------ #
    # Computed Properties                                                  #
    # ------------------------------------------------------------------ #
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def is_student(self) -> bool:
        return self.role == UserRole.STUDENT

    @property
    def is_company(self) -> bool:
        return self.role == UserRole.COMPANY

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    # ------------------------------------------------------------------ #
    # Serialization Helper                                                 #
    # ------------------------------------------------------------------ #
    def to_dict(self) -> dict:
        """Return a safe public representation (no password hash)."""
        return {
            "id": self.id,
            "email": self.email,
            "role": self.role.value,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "phone": self.phone,
            "profile_picture_url": self.profile_picture_url,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    # ------------------------------------------------------------------ #
    # Dunder                                                               #
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return (
            f"<User id={self.id} email={self.email!r} role={self.role.value}>"
        )
