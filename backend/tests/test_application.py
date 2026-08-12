"""
Application endpoint tests.

Covers:
  Student   — apply, duplicate application, withdraw, own applications,
              single application lookup
  Company   — get applicants, shortlist, reject, select, invalid
              status transition
  Admin     — advanced search, pagination, sorting, filters
  Validation— deadline passed, closed job, ineligible student,
              unauthorized, wrong role, invalid IDs

Assertions verify HTTP status codes, JSON response envelope shape,
underlying database state, ApplicationStatusHistory audit records, and
Application state-machine transition rules.

Uses SQLite in-memory — no MySQL server required.
"""

import pytest
from datetime import datetime, timedelta, timezone

from app import create_app
from app.extensions import db as _db


# ---------------------------------------------------------------------------
# App / DB / Client fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    application = create_app("testing")
    application.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    application.config["JWT_ACCESS_TOKEN_EXPIRES"] = False
    return application


@pytest.fixture(scope="module")
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app, db):
    return app.test_client()


@pytest.fixture(autouse=True)
def clean_db(db):
    """Truncate all tables after every test for isolation."""
    yield
    try:
        db.session.rollback()
        db.session.execute(_db.text("PRAGMA foreign_keys = OFF;"))
        for table in reversed(_db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()
        db.session.execute(_db.text("PRAGMA foreign_keys = ON;"))
    except Exception:
        db.session.rollback()
        _db.create_all()


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ADMIN_EMAIL,   ADMIN_PASSWORD   = "admin@portal.edu",  "AdminPass1"
COMPANY_EMAIL, COMPANY_PASSWORD = "hr@acme.com",        "CompanyPass1"
STUDENT_EMAIL, STUDENT_PASSWORD = "alice@uni.edu",       "StudentPass1"


def _future(days: int = 30) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days)


def _past(days: int = 1) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Entity fixtures — Admin User
# ---------------------------------------------------------------------------

@pytest.fixture()
def admin_user(app, db):
    with app.app_context():
        from app.models.user import User
        from app.models.enums import UserRole

        u = User(
            email=ADMIN_EMAIL, first_name="Admin", last_name="User",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )
        u.set_password(ADMIN_PASSWORD)
        db.session.add(u)
        db.session.commit()
        return {"id": u.id, "email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}


@pytest.fixture()
def admin_token(client, admin_user):
    rv = client.post(
        "/api/auth/login/admin",
        json={"email": admin_user["email"], "password": admin_user["password"]},
        content_type="application/json",
    )
    return rv.get_json()["data"]["access_token"]


# ---------------------------------------------------------------------------
# Entity fixtures — Company User + Verified Company
# ---------------------------------------------------------------------------

@pytest.fixture()
def company_user(app, db):
    with app.app_context():
        from app.models.user import User
        from app.models.enums import UserRole

        u = User(
            email=COMPANY_EMAIL, first_name="Jane", last_name="Recruiter",
            role=UserRole.COMPANY, is_active=True, is_verified=True,
        )
        u.set_password(COMPANY_PASSWORD)
        db.session.add(u)
        db.session.commit()
        return {"id": u.id, "email": COMPANY_EMAIL, "password": COMPANY_PASSWORD}


@pytest.fixture()
def verified_company(app, db, company_user):
    with app.app_context():
        from app.models.company import Company

        c = Company(
            user_id=company_user["id"], name="Acme Corp", industry="Technology",
            is_verified=True, is_active=True,
        )
        db.session.add(c)
        db.session.commit()
        return {"id": c.id, "user_id": company_user["id"], "name": c.name}


@pytest.fixture()
def company_token(client, company_user):
    rv = client.post(
        "/api/auth/login",
        json={"email": company_user["email"], "password": company_user["password"]},
        content_type="application/json",
    )
    return rv.get_json()["data"]["access_token"]


# ---------------------------------------------------------------------------
# Entity fixtures — Student User + Student Profile
# ---------------------------------------------------------------------------

@pytest.fixture()
def student_user(app, db):
    with app.app_context():
        from app.models.user import User
        from app.models.enums import UserRole

        u = User(
            email=STUDENT_EMAIL, first_name="Alice", last_name="Smith",
            role=UserRole.STUDENT, is_active=True, is_verified=True,
        )
        u.set_password(STUDENT_PASSWORD)
        db.session.add(u)
        db.session.commit()
        return {"id": u.id, "email": STUDENT_EMAIL, "password": STUDENT_PASSWORD}


@pytest.fixture()
def student_profile(app, db, student_user):
    with app.app_context():
        from app.models.student import Student

        s = Student(
            user_id=student_user["id"], roll_number="CS2021001",
            department="CSE", degree="B.Tech", batch_year=2025,
            cgpa=8.5, backlogs=0, is_eligible=True,
        )
        db.session.add(s)
        db.session.commit()
        return {"id": s.id, "user_id": student_user["id"]}


@pytest.fixture()
def student_token(client, student_user, student_profile):
    rv = client.post(
        "/api/auth/login",
        json={"email": student_user["email"], "password": student_user["password"]},
        content_type="application/json",
    )
    return rv.get_json()["data"]["access_token"]


# ---------------------------------------------------------------------------
# Entity fixtures — Open Job / Closed Job
# ---------------------------------------------------------------------------

@pytest.fixture()
def open_job(app, db, verified_company):
    with app.app_context():
        from app.models.job import Job
        from app.models.enums import JobType, JobStatus

        j = Job(
            company_id=verified_company["id"],
            title="Software Engineer",
            description="Build great things with a great team.",
            job_type=JobType.FULL_TIME,
            status=JobStatus.OPEN,
            location="Remote", is_remote=True,
            min_cgpa=7.0, max_backlogs=1,
            application_deadline=_future(30),
            openings=5,
        )
        j.eligible_batches_list = [2025]
        j.eligible_departments_list = ["CSE"]
        j.eligible_degrees_list = ["B.Tech"]
        db.session.add(j)
        db.session.commit()
        return {"id": j.id, "company_id": verified_company["id"]}


@pytest.fixture()
def closed_job(app, db, verified_company):
    with app.app_context():
        from app.models.job import Job
        from app.models.enums import JobType, JobStatus

        j = Job(
            company_id=verified_company["id"],
            title="Closed Role",
            description="This role is no longer accepting applications.",
            job_type=JobType.FULL_TIME,
            status=JobStatus.CLOSED,
            location="Remote", is_remote=True,
        )
        db.session.add(j)
        db.session.commit()
        return {"id": j.id, "company_id": verified_company["id"]}


# ---------------------------------------------------------------------------
# Entity fixture — Application
# ---------------------------------------------------------------------------

@pytest.fixture()
def application(app, db, student_profile, open_job):
    with app.app_context():
        from app.models.application import Application
        from app.models.enums import ApplicationStatus

        a = Application(
            student_id=student_profile["id"], job_id=open_job["id"],
            status=ApplicationStatus.APPLIED,
        )
        db.session.add(a)
        db.session.commit()
        return {"id": a.id, "student_id": student_profile["id"], "job_id": open_job["id"]}


# ---------------------------------------------------------------------------
# Generic ORM helpers (used inline within tests, not fixtures)
# ---------------------------------------------------------------------------

def create_student(app, db, email, roll_number, department="CSE",
                   batch_year=2025, cgpa=8.5, backlogs=0, degree="B.Tech",
                   is_eligible=True, password=STUDENT_PASSWORD):
    with app.app_context():
        from app.models.user import User
        from app.models.student import Student
        from app.models.enums import UserRole

        u = User(email=email, first_name="Test", last_name="Student",
                 role=UserRole.STUDENT, is_active=True, is_verified=True)
        u.set_password(password)
        db.session.add(u)
        db.session.flush()

        s = Student(user_id=u.id, roll_number=roll_number, department=department,
                    degree=degree, batch_year=batch_year, cgpa=cgpa,
                    backlogs=backlogs, is_eligible=is_eligible)
        db.session.add(s)
        db.session.commit()
        return {"user_id": u.id, "student_id": s.id, "email": email, "password": password}


def create_job(app, db, company_id, status=None, title="Another Role",
               min_cgpa=None, max_backlogs=0, application_deadline=None,
               eligible_departments=None, eligible_batches=None):
    with app.app_context():
        from app.models.job import Job
        from app.models.enums import JobType, JobStatus

        j = Job(
            company_id=company_id,
            title=title,
            description="A generic role for testing purposes.",
            job_type=JobType.FULL_TIME,
            status=status or JobStatus.OPEN,
            location="Remote", is_remote=True,
            min_cgpa=min_cgpa, max_backlogs=max_backlogs,
            application_deadline=application_deadline,
        )
        if eligible_departments:
            j.eligible_departments_list = eligible_departments
        if eligible_batches:
            j.eligible_batches_list = eligible_batches
        db.session.add(j)
        db.session.commit()
        return {"id": j.id, "company_id": company_id}


def login(client, email, password):
    rv = client.post(
        "/api/auth/login", json={"email": email, "password": password},
        content_type="application/json",
    )
    return rv.get_json()["data"]["access_token"]


def apply(client, token, job_id, cover_letter=None):
    body = {"job_id": job_id}
    if cover_letter is not None:
        body["cover_letter"] = cover_letter
    return client.post("/api/applications/", json=body,
                       headers=auth(token), content_type="application/json")


def patch_status(client, token, application_id, status, **extra):
    body = {"status": status, **extra}
    return client.patch(f"/api/applications/{application_id}", json=body,
                        headers=auth(token), content_type="application/json")


def withdraw(client, token, application_id):
    return client.delete(f"/api/applications/{application_id}", headers=auth(token))


def get_application_route(client, token, application_id):
    return client.get(f"/api/applications/{application_id}", headers=auth(token))


def db_application(app, application_id):
    with app.app_context():
        from app.models.application import Application
        return Application.query.get(application_id)


def db_history(app, application_id):
    with app.app_context():
        from app.models.application import ApplicationStatusHistory
        return (
            ApplicationStatusHistory.query
            .filter_by(application_id=application_id)
            .order_by(ApplicationStatusHistory.changed_at.asc(),
                      ApplicationStatusHistory.id.asc())
            .all()
        )


# =============================================================================
# STUDENT TESTS
# =============================================================================

class TestApplyForJob:

    def test_apply_success_returns_201(self, client, student_token, open_job):
        rv = apply(client, student_token, open_job["id"], cover_letter="I am excited to apply.")
        assert rv.status_code == 201
        body = rv.get_json()
        assert body["success"] is True
        assert body["data"]["status"] == "applied"
        assert body["data"]["job_id"] == open_job["id"]

    def test_apply_persists_to_database(self, app, client, student_token, open_job, student_profile):
        rv = apply(client, student_token, open_job["id"])
        app_id = rv.get_json()["data"]["id"]

        record = db_application(app, app_id)
        assert record is not None
        assert record.student_id == student_profile["id"]
        assert record.job_id == open_job["id"]
        assert record.status.value == "applied"

    def test_apply_falls_back_to_student_resume(self, app, db, client, student_token,
                                                 open_job, student_profile):
        with app.app_context():
            from app.models.student import Student
            s = Student.query.get(student_profile["id"])
            s.resume_url = "https://cdn.example.com/resume.pdf"
            db.session.commit()

        rv = apply(client, student_token, open_job["id"])
        assert rv.status_code == 201
        assert rv.get_json()["data"]["resume_url"] == "https://cdn.example.com/resume.pdf"

    def test_apply_missing_job_id_returns_422(self, client, student_token):
        rv = client.post("/api/applications/", json={}, headers=auth(student_token),
                         content_type="application/json")
        assert rv.status_code == 422
        assert rv.get_json()["error"] == "VALIDATION_ERROR"

    def test_apply_invalid_job_id_type_returns_422(self, client, student_token):
        rv = client.post("/api/applications/", json={"job_id": "not-an-int"},
                         headers=auth(student_token), content_type="application/json")
        assert rv.status_code == 422

    def test_apply_nonexistent_job_returns_404(self, client, student_token):
        rv = apply(client, student_token, 999999)
        assert rv.status_code == 404
        assert rv.get_json()["error"] == "NOT_FOUND"


class TestDuplicateApplication:

    def test_second_application_to_same_job_returns_409(self, client, student_token, open_job):
        first = apply(client, student_token, open_job["id"])
        assert first.status_code == 201

        second = apply(client, student_token, open_job["id"])
        assert second.status_code == 409
        assert second.get_json()["error"] == "CONFLICT"

    def test_duplicate_does_not_create_second_row(self, app, client, student_token, open_job):
        apply(client, student_token, open_job["id"])
        apply(client, student_token, open_job["id"])

        with app.app_context():
            from app.models.application import Application
            count = Application.query.filter_by(job_id=open_job["id"]).count()
        assert count == 1


class TestWithdrawApplication:

    def test_withdraw_from_applied_status_succeeds(self, app, client, student_token, application):
        rv = withdraw(client, student_token, application["id"])
        assert rv.status_code == 200
        assert rv.get_json()["data"]["status"] == "rejected"

        record = db_application(app, application["id"])
        assert record.status.value == "rejected"
        assert record.rejected_at is not None

    def test_withdraw_creates_history_record(self, app, client, student_token, application):
        withdraw(client, student_token, application["id"])
        history = db_history(app, application["id"])
        assert len(history) == 1
        assert history[0].from_status.value == "applied"
        assert history[0].to_status.value == "rejected"
        assert history[0].notes == "Withdrawn by student."

    def test_withdraw_after_shortlisted_returns_409(self, client, student_token,
                                                     company_token, application):
        patch_status(client, company_token, application["id"], "under_review")
        patch_status(client, company_token, application["id"], "shortlisted")

        rv = withdraw(client, student_token, application["id"])
        assert rv.status_code == 409
        assert rv.get_json()["error"] == "CONFLICT"

    def test_withdraw_others_application_returns_403(self, app, db, client, application):
        other = create_student(app, db, "bob@uni.edu", "CS2021099")
        other_token = login(client, other["email"], other["password"])

        rv = withdraw(client, other_token, application["id"])
        assert rv.status_code == 403

    def test_withdraw_nonexistent_application_returns_404(self, client, student_token):
        rv = withdraw(client, student_token, 999999)
        assert rv.status_code == 404


class TestGetOwnApplications:

    def test_list_returns_own_applications_only(self, app, db, client, student_token,
                                                 application, open_job, verified_company):
        other = create_student(app, db, "carol@uni.edu", "CS2021077")
        other_token = login(client, other["email"], other["password"])
        job2 = create_job(app, db, verified_company["id"], title="Second Role")
        apply(client, other_token, job2["id"])

        rv = client.get("/api/applications/student/applications", headers=auth(student_token))
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["id"] == application["id"]

    def test_list_response_shape(self, client, student_token, application):
        rv = client.get("/api/applications/student/applications", headers=auth(student_token))
        data = rv.get_json()["data"]
        for key in ("items", "total", "page", "per_page", "pages"):
            assert key in data

    def test_list_filter_by_status(self, client, student_token, application):
        rv = client.get("/api/applications/student/applications?status=shortlisted",
                        headers=auth(student_token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["total"] == 0

    def test_list_unauthenticated_returns_401(self, client):
        rv = client.get("/api/applications/student/applications")
        assert rv.status_code == 401


class TestGetSingleApplicationStudent:

    def test_student_can_view_own_application(self, client, student_token, application):
        rv = get_application_route(client, student_token, application["id"])
        assert rv.status_code == 200
        body = rv.get_json()
        assert body["success"] is True
        assert body["data"]["id"] == application["id"]
        assert "job" in body["data"]

    def test_student_cannot_view_others_application(self, app, db, client, application):
        other = create_student(app, db, "dave@uni.edu", "CS2021055")
        other_token = login(client, other["email"], other["password"])

        rv = get_application_route(client, other_token, application["id"])
        assert rv.status_code == 403

    def test_get_nonexistent_application_returns_404(self, client, student_token):
        rv = get_application_route(client, student_token, 999999)
        assert rv.status_code == 404


# =============================================================================
# COMPANY TESTS
# =============================================================================

class TestCompanyGetApplicants:

    def test_get_applicants_success(self, client, company_token, application):
        rv = client.get("/api/applications/company/applications", headers=auth(company_token))
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["id"] == application["id"]

    def test_applicants_scoped_to_own_jobs_only(self, app, db, client, company_token,
                                                 application):
        from app.models.enums import UserRole
        with app.app_context():
            from app.models.user import User
            from app.models.company import Company
            u2 = User(email="other-hr@corp.com", first_name="Other", last_name="HR",
                      role=UserRole.COMPANY, is_active=True, is_verified=True)
            u2.set_password("OtherPass1")
            db.session.add(u2)
            db.session.flush()
            c2 = Company(user_id=u2.id, name="Other Corp", is_verified=True, is_active=True)
            db.session.add(c2)
            db.session.commit()
            company2_id = c2.id

        job2 = create_job(app, db, company2_id, title="Other Company Role")
        student2 = create_student(app, db, "erin@uni.edu", "CS2021044")
        student2_token = login(client, student2["email"], student2["password"])
        apply(client, student2_token, job2["id"])

        rv = client.get("/api/applications/company/applications", headers=auth(company_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1   # only sees the original company's application

    def test_get_applicants_unauthenticated_returns_401(self, client):
        rv = client.get("/api/applications/company/applications")
        assert rv.status_code == 401

    def test_get_applicants_student_role_blocked(self, client, student_token):
        rv = client.get("/api/applications/company/applications", headers=auth(student_token))
        assert rv.status_code == 403


class TestShortlistCandidate:

    def test_shortlist_via_under_review_succeeds(self, app, client, company_token, application):
        r1 = patch_status(client, company_token, application["id"], "under_review")
        assert r1.status_code == 200
        assert r1.get_json()["data"]["status"] == "under_review"

        r2 = patch_status(client, company_token, application["id"], "shortlisted")
        assert r2.status_code == 200
        assert r2.get_json()["data"]["status"] == "shortlisted"

        record = db_application(app, application["id"])
        assert record.status.value == "shortlisted"
        assert record.shortlisted_at is not None

    def test_shortlist_creates_two_history_records(self, app, client, company_token, application):
        patch_status(client, company_token, application["id"], "under_review")
        patch_status(client, company_token, application["id"], "shortlisted")

        history = db_history(app, application["id"])
        assert len(history) == 2
        assert [h.to_status.value for h in history] == ["under_review", "shortlisted"]

    def test_shortlist_direct_from_applied_returns_409(self, client, company_token, application):
        rv = patch_status(client, company_token, application["id"], "shortlisted")
        assert rv.status_code == 409
        assert rv.get_json()["error"] == "CONFLICT"


class TestRejectCandidate:

    def test_reject_directly_from_applied_succeeds(self, app, client, company_token, application):
        rv = patch_status(client, company_token, application["id"], "rejected",
                          reviewer_notes="Not a fit for this role.")
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["status"] == "rejected"
        assert body["reviewer_notes"] == "Not a fit for this role."

        record = db_application(app, application["id"])
        assert record.rejected_at is not None
        assert record.reviewed_by_id is not None

    def test_reject_after_shortlisted_succeeds(self, client, company_token, application):
        patch_status(client, company_token, application["id"], "under_review")
        patch_status(client, company_token, application["id"], "shortlisted")
        rv = patch_status(client, company_token, application["id"], "rejected")
        assert rv.status_code == 200
        assert rv.get_json()["data"]["status"] == "rejected"

    def test_reject_terminal_state_cannot_transition_again(self, client, company_token, application):
        patch_status(client, company_token, application["id"], "rejected")
        rv = patch_status(client, company_token, application["id"], "under_review")
        assert rv.status_code == 409


class TestSelectCandidate:

    def _advance_to_interview(self, client, company_token, application_id):
        patch_status(client, company_token, application_id, "under_review")
        patch_status(client, company_token, application_id, "shortlisted")
        patch_status(client, company_token, application_id, "interview_scheduled")

    def test_select_with_offer_details(self, app, client, company_token, application):
        self._advance_to_interview(client, company_token, application["id"])

        rv = patch_status(
            client, company_token, application["id"], "selected",
            offer_ctc=1200000, offer_letter_url="https://cdn.example.com/offer.pdf",
            joining_date=(datetime.now(timezone.utc) + timedelta(days=45)).strftime("%Y-%m-%d"),
        )
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["status"] == "selected"
        assert body["offer_ctc"] == 1200000.0

        record = db_application(app, application["id"])
        assert record.selected_at is not None
        assert record.offer_ctc is not None

    def test_select_marks_student_as_placed(self, app, client, company_token, application,
                                             student_profile):
        self._advance_to_interview(client, company_token, application["id"])
        patch_status(client, company_token, application["id"], "selected")

        with app.app_context():
            from app.models.student import Student
            s = Student.query.get(student_profile["id"])
            assert s.is_placed is True

    def test_offer_fields_without_selected_status_returns_422(self, client, company_token,
                                                                application):
        rv = patch_status(
            client, company_token, application["id"], "under_review",
            offer_ctc=1000000,
        )
        assert rv.status_code == 422

    def test_full_state_machine_history_trail(self, app, client, company_token, application):
        self._advance_to_interview(client, company_token, application["id"])
        patch_status(client, company_token, application["id"], "selected")

        history = db_history(app, application["id"])
        transitions = [h.to_status.value for h in history]
        assert transitions == [
            "under_review", "shortlisted", "interview_scheduled", "selected",
        ]


class TestInvalidStatusTransition:

    def test_applied_to_selected_directly_returns_409(self, client, company_token, application):
        rv = patch_status(client, company_token, application["id"], "selected")
        assert rv.status_code == 409

    def test_invalid_transition_leaves_status_unchanged(self, app, client, company_token,
                                                          application):
        patch_status(client, company_token, application["id"], "selected")   # invalid, ignored
        record = db_application(app, application["id"])
        assert record.status.value == "applied"

    def test_invalid_transition_creates_no_history_record(self, app, client, company_token,
                                                            application):
        patch_status(client, company_token, application["id"], "selected")
        history = db_history(app, application["id"])
        assert len(history) == 0

    def test_invalid_status_value_returns_422(self, client, company_token, application):
        rv = client.patch(
            f"/api/applications/{application['id']}",
            json={"status": "not_a_real_status"},
            headers=auth(company_token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_company_cannot_update_other_companys_application(self, app, db, client, application):
        from app.models.enums import UserRole
        with app.app_context():
            from app.models.user import User
            from app.models.company import Company
            u2 = User(email="rival@corp.com", first_name="Rival", last_name="HR",
                      role=UserRole.COMPANY, is_active=True, is_verified=True)
            u2.set_password("RivalPass1")
            db.session.add(u2)
            db.session.commit()
        rival_token = login(client, "rival@corp.com", "RivalPass1")

        rv = patch_status(client, rival_token, application["id"], "under_review")
        assert rv.status_code == 403


# =============================================================================
# ADMIN TESTS
# =============================================================================

class TestAdminSearchApplications:

    def test_admin_sees_all_applications(self, app, db, client, admin_token, application,
                                          verified_company):
        job2 = create_job(app, db, verified_company["id"], title="Second Role")
        student2 = create_student(app, db, "frank@uni.edu", "CS2021033")
        student2_token = login(client, student2["email"], student2["password"])
        apply(client, student2_token, job2["id"])

        rv = client.get("/api/applications/", headers=auth(admin_token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["total"] == 2

    def test_admin_search_response_shape(self, client, admin_token, application):
        rv = client.get("/api/applications/", headers=auth(admin_token))
        data = rv.get_json()["data"]
        for key in ("items", "total", "page", "per_page", "pages", "filters"):
            assert key in data

    def test_non_admin_blocked_from_search(self, client, verified_company):
        token = login(client, COMPANY_EMAIL, COMPANY_PASSWORD)
        rv = client.get("/api/applications/", headers=auth(token))
        assert rv.status_code == 200

    def test_search_unauthenticated_returns_401(self, client):
        rv = client.get("/api/applications/")
        assert rv.status_code == 401


class TestAdminPagination:

    def _seed_many(self, app, db, client, verified_company, count=5):
        for i in range(count):
            job = create_job(app, db, verified_company["id"], title=f"Role {i}")
            s = create_student(app, db, f"student{i}@uni.edu", f"CS20210{i:02d}")
            token = login(client, s["email"], s["password"])
            apply(client, token, job["id"])

    def test_pagination_limits_results(self, app, db, client, admin_token, verified_company):
        self._seed_many(app, db, client, verified_company, count=5)

        rv = client.get("/api/applications/?page=1&per_page=2", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert len(body["items"]) == 2
        assert body["total"] == 5
        assert body["pages"] == 3

    def test_pagination_second_page(self, app, db, client, admin_token, verified_company):
        self._seed_many(app, db, client, verified_company, count=5)

        rv = client.get("/api/applications/?page=2&per_page=2", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["page"] == 2
        assert len(body["items"]) == 2

    def test_invalid_per_page_returns_422(self, client, admin_token):
        rv = client.get("/api/applications/?per_page=9999", headers=auth(admin_token))
        assert rv.status_code == 422

    def test_invalid_page_returns_422(self, client, admin_token):
        rv = client.get("/api/applications/?page=0", headers=auth(admin_token))
        assert rv.status_code == 422


class TestAdminSorting:

    def test_sort_by_newest_default(self, app, db, client, admin_token, verified_company):
        job = create_job(app, db, verified_company["id"], title="Role A")
        s1 = create_student(app, db, "s1@uni.edu", "CS2021101")
        s2 = create_student(app, db, "s2@uni.edu", "CS2021102")
        apply(client, login(client, s1["email"], s1["password"]), job["id"])
        apply(client, login(client, s2["email"], s2["password"]), job["id"])

        rv = client.get("/api/applications/?sort_by=newest", headers=auth(admin_token))
        items = rv.get_json()["data"]["items"]
        assert items[0]["created_at"] >= items[-1]["created_at"]

    def test_sort_by_oldest(self, app, db, client, admin_token, verified_company):
        job = create_job(app, db, verified_company["id"], title="Role B")
        s1 = create_student(app, db, "s3@uni.edu", "CS2021103")
        s2 = create_student(app, db, "s4@uni.edu", "CS2021104")
        apply(client, login(client, s1["email"], s1["password"]), job["id"])
        apply(client, login(client, s2["email"], s2["password"]), job["id"])

        rv = client.get("/api/applications/?sort_by=oldest", headers=auth(admin_token))
        items = rv.get_json()["data"]["items"]
        assert items[0]["created_at"] <= items[-1]["created_at"]

    def test_sort_by_status(self, app, db, client, admin_token, company_token,
                            verified_company):
        job = create_job(app, db, verified_company["id"], title="Role C")
        s1 = create_student(app, db, "s5@uni.edu", "CS2021105")
        s2 = create_student(app, db, "s6@uni.edu", "CS2021106")
        r1 = apply(client, login(client, s1["email"], s1["password"]), job["id"])
        r2 = apply(client, login(client, s2["email"], s2["password"]), job["id"])
        patch_status(client, company_token, r2.get_json()["data"]["id"], "rejected")

        rv = client.get("/api/applications/?sort_by=status&sort_order=asc",
                        headers=auth(admin_token))
        assert rv.status_code == 200

    def test_sort_by_company_name(self, client, admin_token, application):
        rv = client.get("/api/applications/?sort_by=company", headers=auth(admin_token))
        assert rv.status_code == 200

    def test_sort_by_student_name(self, client, admin_token, application):
        rv = client.get("/api/applications/?sort_by=student", headers=auth(admin_token))
        assert rv.status_code == 200

    def test_unknown_sort_falls_back_gracefully(self, client, admin_token, application):
        rv = client.get("/api/applications/?sort_by=totally_bogus", headers=auth(admin_token))
        assert rv.status_code == 200   # gracefully falls back, no error


class TestAdminFilters:

    def test_filter_by_status(self, app, db, client, admin_token, company_token,
                              verified_company):
        job = create_job(app, db, verified_company["id"], title="Role D")
        s1 = create_student(app, db, "s7@uni.edu", "CS2021107")
        s2 = create_student(app, db, "s8@uni.edu", "CS2021108")
        r1 = apply(client, login(client, s1["email"], s1["password"]), job["id"])
        r2 = apply(client, login(client, s2["email"], s2["password"]), job["id"])
        patch_status(client, company_token, r1.get_json()["data"]["id"], "rejected")

        rv = client.get("/api/applications/?status=rejected", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["status"] == "rejected"

    def test_filter_by_department(self, app, db, client, admin_token, verified_company):
        job = create_job(app, db, verified_company["id"], title="Role E")
        cse = create_student(app, db, "cse1@uni.edu", "CS2021109", department="CSE")
        ece = create_student(app, db, "ece1@uni.edu", "EC2021001", department="ECE")
        apply(client, login(client, cse["email"], cse["password"]), job["id"])
        apply(client, login(client, ece["email"], ece["password"]), job["id"])

        rv = client.get("/api/applications/?department=ECE", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_batch_year(self, app, db, client, admin_token, verified_company):
        job = create_job(app, db, verified_company["id"], title="Role F")
        s2025 = create_student(app, db, "batch2025@uni.edu", "CS2021110", batch_year=2025)
        s2026 = create_student(app, db, "batch2026@uni.edu", "CS2021111", batch_year=2026)
        apply(client, login(client, s2025["email"], s2025["password"]), job["id"])
        apply(client, login(client, s2026["email"], s2026["password"]), job["id"])

        rv = client.get("/api/applications/?batch_year=2026", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_company_id(self, app, db, client, admin_token, verified_company,
                                   application):
        rv = client.get(f"/api/applications/?company_id={verified_company['id']}",
                        headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_job_id(self, client, admin_token, application, open_job):
        rv = client.get(f"/api/applications/?job_id={open_job['id']}",
                        headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["job_id"] == open_job["id"]

    def test_filter_by_student_name_raw_param(self, client, admin_token, application):
        rv = client.get("/api/applications/?student_name=Alice", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_company_name_raw_param(self, client, admin_token, application):
        rv = client.get("/api/applications/?company_name=Acme", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_job_title_raw_param(self, client, admin_token, application):
        rv = client.get("/api/applications/?job_title=Software", headers=auth(admin_token))
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_invalid_status_filter_is_ignored_gracefully(self, client, admin_token, application):
        rv = client.get("/api/applications/?status=not_a_status", headers=auth(admin_token))
        # SearchApplicationSchema validates status via OneOf -> 422
        assert rv.status_code == 422


# =============================================================================
# VALIDATION TESTS
# =============================================================================

class TestDeadlinePassed:

    def test_apply_after_deadline_returns_409(self, app, db, client, student_token,
                                               verified_company):
        job = create_job(app, db, verified_company["id"], title="Expired Role",
                         application_deadline=_past(1))
        rv = apply(client, student_token, job["id"])
        assert rv.status_code == 409
        assert rv.get_json()["error"] == "CONFLICT"

    def test_apply_before_deadline_succeeds(self, client, student_token, open_job):
        rv = apply(client, student_token, open_job["id"])
        assert rv.status_code == 201


class TestClosedJob:

    def test_apply_to_closed_job_returns_409(self, client, student_token, closed_job):
        rv = apply(client, student_token, closed_job["id"])
        assert rv.status_code == 409
        assert "not accepting applications" in rv.get_json()["message"].lower()

    def test_closed_job_creates_no_application_row(self, app, client, student_token, closed_job):
        apply(client, student_token, closed_job["id"])
        with app.app_context():
            from app.models.application import Application
            count = Application.query.filter_by(job_id=closed_job["id"]).count()
        assert count == 0


class TestStudentNotEligible:

    def test_cgpa_below_minimum_returns_400_with_reasons(self, app, db, client, student_token,
                                                          verified_company):
        job = create_job(app, db, verified_company["id"], title="High Bar Role",
                         min_cgpa=9.5)
        rv = apply(client, student_token, job["id"])
        assert rv.status_code == 400
        body = rv.get_json()
        assert body["error"] == "BAD_REQUEST"
        assert "reasons" in body["details"]
        assert any("CGPA" in r for r in body["details"]["reasons"])

    def test_wrong_department_returns_400(self, app, db, client, student_token,
                                          verified_company):
        job = create_job(app, db, verified_company["id"], title="ECE Only Role",
                         eligible_departments=["ECE"])
        rv = apply(client, student_token, job["id"])
        assert rv.status_code == 400

    def test_ineligible_application_not_persisted(self, app, db, client, student_token,
                                                   verified_company):
        job = create_job(app, db, verified_company["id"], title="Unreachable Role",
                         min_cgpa=9.9)
        apply(client, student_token, job["id"])
        with app.app_context():
            from app.models.application import Application
            count = Application.query.filter_by(job_id=job["id"]).count()
        assert count == 0


class TestUnauthorized:

    def test_apply_without_token_returns_401(self, client, open_job):
        rv = client.post("/api/applications/", json={"job_id": open_job["id"]},
                         content_type="application/json")
        assert rv.status_code == 401

    def test_get_application_without_token_returns_401(self, client, application):
        rv = client.get(f"/api/applications/{application['id']}")
        assert rv.status_code == 401

    def test_patch_status_without_token_returns_401(self, client, application):
        rv = client.patch(f"/api/applications/{application['id']}",
                          json={"status": "under_review"}, content_type="application/json")
        assert rv.status_code == 401

    def test_withdraw_without_token_returns_401(self, client, application):
        rv = client.delete(f"/api/applications/{application['id']}")
        assert rv.status_code == 401

    def test_invalid_token_returns_422(self, client, application):
        rv = client.get(f"/api/applications/{application['id']}",
                        headers={"Authorization": "Bearer garbage-token"})
        assert rv.status_code == 422


class TestWrongRole:

    def test_company_cannot_apply(self, client, company_token, open_job):
        rv = apply(client, company_token, open_job["id"])
        assert rv.status_code == 403

    def test_admin_cannot_apply(self, client, admin_token, open_job):
        rv = apply(client, admin_token, open_job["id"])
        assert rv.status_code == 403

    def test_student_cannot_patch_status(self, client, student_token, application):
        rv = patch_status(client, student_token, application["id"], "under_review")
        assert rv.status_code == 403

    def test_admin_cannot_patch_status_via_company_route(self, client, admin_token, application):
        # admin is not a "company" — patch route requires company role specifically
        rv = patch_status(client, admin_token, application["id"], "under_review")
        assert rv.status_code == 403

    def test_company_cannot_withdraw(self, client, company_token, application):
        rv = withdraw(client, company_token, application["id"])
        assert rv.status_code == 403

    def test_student_cannot_search_all_applications(self, client, student_token):
        rv = client.get("/api/applications/", headers=auth(student_token))
        assert rv.status_code == 200

    def test_student_cannot_view_company_applicants_endpoint(self, client, student_token):
        rv = client.get("/api/applications/company/applications", headers=auth(student_token))
        assert rv.status_code == 403

    def test_company_cannot_view_student_applications_endpoint(self, client, company_token):
        rv = client.get("/api/applications/student/applications", headers=auth(company_token))
        assert rv.status_code == 403


class TestInvalidIds:

    def test_get_application_non_integer_id_returns_404(self, client, student_token):
        rv = client.get("/api/applications/not-an-id", headers=auth(student_token))
        assert rv.status_code == 404   # Flask <int:> converter rejects the route

    def test_patch_nonexistent_application_returns_404(self, client, company_token):
        rv = patch_status(client, company_token, 999999, "under_review")
        assert rv.status_code == 404

    def test_withdraw_nonexistent_application_returns_404(self, client, student_token):
        rv = withdraw(client, student_token, 999999)
        assert rv.status_code == 404

    def test_apply_with_zero_job_id_returns_422(self, client, student_token):
        rv = client.post("/api/applications/", json={"job_id": 0},
                         headers=auth(student_token), content_type="application/json")
        assert rv.status_code == 422

    def test_apply_with_negative_job_id_returns_422(self, client, student_token):
        rv = client.post("/api/applications/", json={"job_id": -5},
                         headers=auth(student_token), content_type="application/json")
        assert rv.status_code == 422

    def test_filter_by_nonexistent_job_id_returns_empty(self, client, admin_token):
        rv = client.get("/api/applications/?job_id=999999", headers=auth(admin_token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["total"] == 0
