"""
Model-layer tests.

These tests work entirely in-memory (SQLite via SQLAlchemy) and do not
require a running MySQL server, making them fast and CI-friendly.

Run with:
    cd backend && pytest tests/test_models.py -v
"""

import pytest
from datetime import date, datetime, timezone

from app.extensions import db as _db
from app.models import (
    User, Student, Company, Job, Application,
    ApplicationStatusHistory, Interview, Notification,
    UserRole, JobType, JobStatus,
    ApplicationStatus, InterviewMode, InterviewStatus,
    NotificationType,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    from app import create_app
    application = create_app("testing")
    # Override to SQLite in-memory so no MySQL needed for unit tests
    application.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    return application


@pytest.fixture(scope="module")
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.remove()
        _db.drop_all()


@pytest.fixture(autouse=True)
def clean_tables(db):
    """Truncate all rows between tests."""
    yield
    db.session.rollback()
    for table in reversed(_db.metadata.sorted_tables):
        db.session.execute(table.delete())
    db.session.commit()


def make_user(db, email="test@example.com", role=UserRole.STUDENT, **kwargs):
    u = User(
        email=email,
        first_name=kwargs.get("first_name", "Test"),
        last_name=kwargs.get("last_name", "User"),
        role=role,
    )
    u.set_password("SecurePass123")
    db.session.add(u)
    db.session.flush()
    return u


def make_student(db, user):
    s = Student(
        user_id=user.id,
        roll_number="CS2021001",
        department="CSE",
        degree="B.Tech",
        batch_year=2025,
        cgpa=8.5,
        backlogs=0,
    )
    db.session.add(s)
    db.session.flush()
    return s


def make_company(db, user):
    c = Company(
        user_id=user.id,
        name="Acme Corp",
        industry="Technology",
    )
    db.session.add(c)
    db.session.flush()
    return c


def make_job(db, company):
    j = Job(
        company_id=company.id,
        title="Software Engineer",
        description="Write great code.",
        job_type=JobType.FULL_TIME,
        status=JobStatus.OPEN,
        min_cgpa=7.0,
        max_backlogs=0,
    )
    j.eligible_batches_list = [2025]
    j.eligible_departments_list = ["CSE", "IT"]
    db.session.add(j)
    db.session.flush()
    return j


# ---------------------------------------------------------------------------
# User Tests
# ---------------------------------------------------------------------------

class TestUser:
    def test_create_user(self, db):
        u = make_user(db)
        assert u.id is not None
        assert u.role == UserRole.STUDENT

    def test_password_hashing(self, db):
        u = make_user(db)
        assert u.check_password("SecurePass123") is True
        assert u.check_password("wrongpassword") is False

    def test_password_too_short_raises(self, db):
        u = User(email="x@x.com", first_name="X", last_name="Y", role=UserRole.ADMIN)
        with pytest.raises(ValueError):
            u.set_password("short")

    def test_full_name(self, db):
        u = make_user(db, first_name="Jane", last_name="Doe")
        assert u.full_name == "Jane Doe"

    def test_role_properties(self, db):
        u = make_user(db, role=UserRole.ADMIN)
        assert u.is_admin is True
        assert u.is_student is False
        assert u.is_company is False

    def test_to_dict_excludes_password(self, db):
        u = make_user(db)
        d = u.to_dict()
        assert "password_hash" not in d
        assert d["email"] == "test@example.com"


# ---------------------------------------------------------------------------
# Student Tests
# ---------------------------------------------------------------------------

class TestStudent:
    def test_create_student(self, db):
        u = make_user(db)
        s = make_student(db, u)
        assert s.id is not None
        assert s.user_id == u.id

    def test_skills_list_roundtrip(self, db):
        u = make_user(db)
        s = make_student(db, u)
        s.skills_list = ["Python", "Flask", "React"]
        assert s.skills_list == ["Python", "Flask", "React"]

    def test_empty_skills_list(self, db):
        u = make_user(db)
        s = make_student(db, u)
        assert s.skills_list == []

    def test_one_to_one_user_relationship(self, db):
        u = make_user(db)
        s = make_student(db, u)
        db.session.commit()
        assert u.student_profile.id == s.id
        assert s.user.email == u.email


# ---------------------------------------------------------------------------
# Company Tests
# ---------------------------------------------------------------------------

class TestCompany:
    def test_create_company(self, db):
        u = make_user(db, role=UserRole.COMPANY)
        c = make_company(db, u)
        assert c.id is not None
        assert c.name == "Acme Corp"

    def test_company_user_relationship(self, db):
        u = make_user(db, role=UserRole.COMPANY)
        c = make_company(db, u)
        db.session.commit()
        assert u.company_profile.id == c.id


# ---------------------------------------------------------------------------
# Job Tests
# ---------------------------------------------------------------------------

class TestJob:
    def test_create_job(self, db):
        u = make_user(db, role=UserRole.COMPANY)
        c = make_company(db, u)
        j = make_job(db, c)
        assert j.id is not None
        assert j.status == JobStatus.OPEN

    def test_eligible_batches_list(self, db):
        u = make_user(db, role=UserRole.COMPANY)
        c = make_company(db, u)
        j = make_job(db, c)
        assert 2025 in j.eligible_batches_list

    def test_student_eligibility_pass(self, db):
        u_c = make_user(db, email="c@c.com", role=UserRole.COMPANY)
        c = make_company(db, u_c)
        j = make_job(db, c)
        u_s = make_user(db, email="s@s.com")
        s = make_student(db, u_s)
        eligible, reasons = j.is_student_eligible(s)
        assert eligible is True
        assert reasons == []

    def test_student_eligibility_fail_cgpa(self, db):
        u_c = make_user(db, email="c2@c.com", role=UserRole.COMPANY)
        c = make_company(db, u_c)
        j = make_job(db, c)
        j.min_cgpa = 9.5
        u_s = make_user(db, email="s2@s.com")
        s = make_student(db, u_s)  # cgpa=8.5
        eligible, reasons = j.is_student_eligible(s)
        assert eligible is False
        assert any("CGPA" in r for r in reasons)


# ---------------------------------------------------------------------------
# Application & Status History Tests
# ---------------------------------------------------------------------------

class TestApplication:
    def _setup(self, db):
        u_c = make_user(db, email="co@co.com", role=UserRole.COMPANY)
        c = make_company(db, u_c)
        j = make_job(db, c)
        u_s = make_user(db, email="st@st.com")
        s = make_student(db, u_s)
        app = Application(
            student_id=s.id,
            job_id=j.id,
            status=ApplicationStatus.APPLIED,
        )
        _db.session.add(app)
        _db.session.flush()
        return s, j, app

    def test_create_application(self, db):
        _, _, app = self._setup(db)
        assert app.id is not None
        assert app.status == ApplicationStatus.APPLIED

    def test_valid_transition(self, db):
        _, _, app = self._setup(db)
        app.transition_to(ApplicationStatus.UNDER_REVIEW)
        assert app.status == ApplicationStatus.UNDER_REVIEW

    def test_invalid_transition_raises(self, db):
        _, _, app = self._setup(db)
        with pytest.raises(ValueError):
            app.transition_to(ApplicationStatus.SELECTED)

    def test_full_happy_path(self, db):
        _, _, app = self._setup(db)
        app.transition_to(ApplicationStatus.UNDER_REVIEW)
        app.transition_to(ApplicationStatus.SHORTLISTED)
        assert app.shortlisted_at is not None
        app.transition_to(ApplicationStatus.INTERVIEW_SCHEDULED)
        app.transition_to(ApplicationStatus.SELECTED)
        assert app.selected_at is not None
        db.session.commit()
        assert app.status_history.count() == 4

    def test_rejection_from_any_stage(self, db):
        _, _, app = self._setup(db)
        app.transition_to(ApplicationStatus.UNDER_REVIEW)
        app.transition_to(ApplicationStatus.REJECTED)
        assert app.rejected_at is not None


# ---------------------------------------------------------------------------
# Interview Tests
# ---------------------------------------------------------------------------

class TestInterview:
    def test_create_interview(self, db):
        u_c = make_user(db, email="ic@ic.com", role=UserRole.COMPANY)
        c = make_company(db, u_c)
        j = make_job(db, c)
        u_s = make_user(db, email="is@is.com")
        s = make_student(db, u_s)
        app = Application(student_id=s.id, job_id=j.id)
        _db.session.add(app)
        _db.session.flush()

        iv = Interview(
            application_id=app.id,
            student_id=s.id,
            job_id=j.id,
            round_number=1,
            round_name="Technical Round",
            mode=InterviewMode.ONLINE,
            scheduled_at=datetime(2025, 9, 1, 10, 0, tzinfo=timezone.utc),
        )
        _db.session.add(iv)
        _db.session.flush()
        assert iv.id is not None
        assert iv.is_online is True
        assert iv.is_completed is False


# ---------------------------------------------------------------------------
# Notification Tests
# ---------------------------------------------------------------------------

class TestNotification:
    def test_create_notification(self, db):
        u = make_user(db)
        n = Notification(
            user_id=u.id,
            type=NotificationType.GENERAL,
            title="Hello",
            message="This is a test notification.",
        )
        db.session.add(n)
        db.session.flush()
        assert n.id is not None
        assert n.is_read is False

    def test_mark_as_read(self, db):
        u = make_user(db)
        n = Notification(user_id=u.id, type=NotificationType.GENERAL,
                         title="T", message="M")
        db.session.add(n)
        db.session.flush()
        n.mark_as_read()
        assert n.is_read is True
        assert n.read_at is not None

    def test_metadata_roundtrip(self, db):
        u = make_user(db)
        n = Notification(user_id=u.id, type=NotificationType.JOB_POSTED,
                         title="T", message="M")
        n.meta_data = {"job_id": 1, "company": "Acme"}
        assert n.meta_data["job_id"] == 1

    def test_factory_application_update(self, db):
        u = make_user(db)
        n = Notification.create_for_application_update(
            user_id=u.id,
            application_id=42,
            job_title="SWE",
            company_name="Google",
            new_status="shortlisted",
        )
        db.session.add(n)
        db.session.flush()
        assert n.type == NotificationType.APPLICATION_UPDATE
        assert "Google" in n.message

    def test_factory_interview(self, db):
        u = make_user(db)
        n = Notification.create_for_interview(
            user_id=u.id,
            interview_id=7,
            job_title="Backend Engineer",
            company_name="Stripe",
            scheduled_at="2025-09-01T10:00:00+00:00",
        )
        db.session.add(n)
        db.session.flush()
        assert n.type == NotificationType.INTERVIEW_SCHEDULED
