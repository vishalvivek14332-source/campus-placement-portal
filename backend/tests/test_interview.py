"""
Interview endpoint tests.

Covers:
  Company   — schedule, update, cancel, complete, record feedback, list own
              interviews, ownership enforcement, past-date / overlap
              validation
  Student   — list own interviews, single interview lookup, blocked from
              every company-only mutation
  Admin     — advanced search, pagination, sorting, filters
  Validation— future-date / meeting-link / venue rules, invalid IDs,
              wrong role, unauthorized, application state-machine
              transitions driven from feedback, ApplicationStatusHistory
              creation

Assertions verify HTTP status codes, JSON response envelope shape,
underlying database state, Interview status, Application status,
ApplicationStatusHistory audit records, and stored feedback/score.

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


def _future(days: int = 2) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days)


def _future_date_time(days: int = 2, hhmmss: str = "10:00:00"):
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%d"), hhmmss


def _past_date_time(days: int = 1, hhmmss: str = "10:00:00"):
    return (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d"), hhmmss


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
# Entity fixture — Open Job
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


# ---------------------------------------------------------------------------
# Entity fixture — Application (pre-advanced to SHORTLISTED so an
# interview can legally be scheduled against it — INTERVIEW_SCHEDULED is
# only reachable from SHORTLISTED in the Application state machine)
# ---------------------------------------------------------------------------

@pytest.fixture()
def application(app, db, student_profile, open_job):
    with app.app_context():
        from app.models.application import Application
        from app.models.enums import ApplicationStatus

        a = Application(
            student_id=student_profile["id"], job_id=open_job["id"],
            status=ApplicationStatus.SHORTLISTED,
        )
        db.session.add(a)
        db.session.commit()
        return {"id": a.id, "student_id": student_profile["id"], "job_id": open_job["id"]}


# ---------------------------------------------------------------------------
# Entity fixture — Interview
#
# Scheduled through the real POST /api/interviews/ endpoint (not raw ORM)
# so the Application state machine actually runs: `application` starts at
# SHORTLISTED and ends this fixture at INTERVIEW_SCHEDULED, exactly as it
# would in production. This lets record_feedback tests legally drive the
# application on to SELECTED / REJECTED afterwards.
# ---------------------------------------------------------------------------

@pytest.fixture()
def interview(client, company_token, application):
    date_str, time_str = _future_date_time(days=2)
    body = {
        "application_id": application["id"],
        "mode": "online",
        "interview_date": date_str,
        "interview_time": time_str,
        "round_number": 1,
        "duration_minutes": 45,
        "meeting_link": "https://meet.example.com/room-1",
    }
    rv = client.post("/api/interviews/", json=body, headers=auth(company_token),
                     content_type="application/json")
    assert rv.status_code == 201
    data = rv.get_json()["data"]
    return {
        "id": data["id"],
        "application_id": application["id"],
        "student_id": application["student_id"],
        "job_id": application["job_id"],
    }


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


def create_company(app, db, email, name, password="OtherPass1"):
    with app.app_context():
        from app.models.user import User
        from app.models.company import Company
        from app.models.enums import UserRole

        u = User(email=email, first_name="Other", last_name="HR",
                 role=UserRole.COMPANY, is_active=True, is_verified=True)
        u.set_password(password)
        db.session.add(u)
        db.session.flush()

        c = Company(user_id=u.id, name=name, is_verified=True, is_active=True)
        db.session.add(c)
        db.session.commit()
        return {"user_id": u.id, "company_id": c.id, "email": email, "password": password}


def create_job(app, db, company_id, status=None, title="Another Role"):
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
        )
        db.session.add(j)
        db.session.commit()
        return {"id": j.id, "company_id": company_id}


def create_shortlisted_application(app, db, student_id, job_id):
    with app.app_context():
        from app.models.application import Application
        from app.models.enums import ApplicationStatus

        a = Application(student_id=student_id, job_id=job_id,
                        status=ApplicationStatus.SHORTLISTED)
        db.session.add(a)
        db.session.commit()
        return {"id": a.id, "student_id": student_id, "job_id": job_id}


def set_application_status(app, db, application_id, status):
    with app.app_context():
        from app.models.application import Application
        a = Application.query.get(application_id)
        a.status = status
        db.session.commit()


def backdate_interview(app, db, interview_id, hours=2):
    """Move scheduled_at into the past so complete_interview() is allowed."""
    with app.app_context():
        from app.models.interview import Interview
        i = Interview.query.get(interview_id)
        i.scheduled_at = datetime.now(timezone.utc) - timedelta(hours=hours)
        db.session.commit()


def login(client, email, password):
    rv = client.post(
        "/api/auth/login", json={"email": email, "password": password},
        content_type="application/json",
    )
    return rv.get_json()["data"]["access_token"]


def db_interview(app, interview_id):
    with app.app_context():
        from app.models.interview import Interview
        return Interview.query.get(interview_id)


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


# ---------------------------------------------------------------------------
# HTTP route helpers
# ---------------------------------------------------------------------------

def schedule(client, token, application_id, mode="online", days_ahead=2,
             meeting_link="https://meet.example.com/room", venue=None,
             round_number=1, duration_minutes=45, interviewer_id=None,
             interview_date=None, interview_time=None):
    if interview_date is None or interview_time is None:
        interview_date, interview_time = _future_date_time(days=days_ahead)
    body = {
        "application_id": application_id,
        "mode": mode,
        "interview_date": interview_date,
        "interview_time": interview_time,
        "round_number": round_number,
        "duration_minutes": duration_minutes,
    }
    if mode == "online" and meeting_link:
        body["meeting_link"] = meeting_link
    if mode == "in_person" and venue:
        body["venue"] = venue
    if mode == "hybrid":
        if meeting_link:
            body["meeting_link"] = meeting_link
        if venue:
            body["venue"] = venue
    if interviewer_id is not None:
        body["interviewer_id"] = interviewer_id
    return client.post("/api/interviews/", json=body, headers=auth(token),
                       content_type="application/json")


def get_interview_route(client, token, interview_id):
    return client.get(f"/api/interviews/{interview_id}", headers=auth(token))


def update_interview_route(client, token, interview_id, **body):
    return client.put(f"/api/interviews/{interview_id}", json=body,
                      headers=auth(token), content_type="application/json")


def cancel_interview_route(client, token, interview_id, reason=None):
    body = {"cancelled_reason": reason} if reason is not None else None
    return client.delete(f"/api/interviews/{interview_id}", json=body,
                         headers=auth(token), content_type="application/json")


def complete_interview_route(client, token, interview_id):
    return client.patch(f"/api/interviews/{interview_id}/complete", headers=auth(token))


def record_feedback_route(client, token, interview_id, **body):
    return client.patch(f"/api/interviews/{interview_id}/feedback", json=body,
                        headers=auth(token), content_type="application/json")


def company_interviews_route(client, token, query=""):
    suffix = f"?{query}" if query else ""
    return client.get(f"/api/interviews/company/interviews{suffix}", headers=auth(token))


def student_interviews_route(client, token, query=""):
    suffix = f"?{query}" if query else ""
    return client.get(f"/api/interviews/student/interviews{suffix}", headers=auth(token))


def admin_search_route(client, token, query=""):
    suffix = f"?{query}" if query else ""
    return client.get(f"/api/interviews/{suffix}", headers=auth(token))


# =============================================================================
# COMPANY TESTS
# =============================================================================

class TestScheduleInterview:

    def test_schedule_success_returns_201(self, client, company_token, application):
        rv = schedule(client, company_token, application["id"])
        assert rv.status_code == 201, f"Failed with {rv.status_code}: {rv.get_json()}"
        body = rv.get_json()
        assert body["success"] is True
        assert body["data"]["application_id"] == application["id"]
        assert body["data"]["status"] == "scheduled"
        assert body["data"]["mode"] == "online"

    def test_schedule_persists_to_database(self, app, client, company_token, application):
        rv = schedule(client, company_token, application["id"])
        interview_id = rv.get_json()["data"]["id"]

        record = db_interview(app, interview_id)
        assert record is not None
        assert record.application_id == application["id"]
        assert record.student_id == application["student_id"]
        assert record.job_id == application["job_id"]

    def test_schedule_transitions_application_to_interview_scheduled(
        self, app, client, company_token, application,
    ):
        schedule(client, company_token, application["id"])
        record = db_application(app, application["id"])
        assert record.status.value == "interview_scheduled"

    def test_schedule_creates_status_history(self, app, client, company_token, application):
        schedule(client, company_token, application["id"])
        history = db_history(app, application["id"])
        assert len(history) == 1
        assert history[0].from_status.value == "shortlisted"
        assert history[0].to_status.value == "interview_scheduled"

    def test_schedule_nonexistent_application_returns_404(self, client, company_token):
        rv = schedule(client, company_token, 999999)
        assert rv.status_code == 404
        assert rv.get_json()["error"] == "NOT_FOUND"

    def test_schedule_rejected_application_returns_409(self, app, db, client, company_token,
                                                        application):
        from app.models.enums import ApplicationStatus
        set_application_status(app, db, application["id"], ApplicationStatus.REJECTED)

        rv = schedule(client, company_token, application["id"])
        assert rv.status_code == 409
        assert rv.get_json()["error"] == "CONFLICT"

    def test_schedule_selected_application_returns_409(self, app, db, client, company_token,
                                                        application):
        from app.models.enums import ApplicationStatus
        set_application_status(app, db, application["id"], ApplicationStatus.SELECTED)

        rv = schedule(client, company_token, application["id"])
        assert rv.status_code == 409
        assert rv.get_json()["error"] == "CONFLICT"

    def test_schedule_invalid_ownership_returns_403(self, app, db, client, application):
        rival = create_company(app, db, "rival@corp.com", "Rival Corp")
        rival_token = login(client, rival["email"], rival["password"])

        rv = schedule(client, rival_token, application["id"])
        assert rv.status_code == 403

    def test_schedule_past_date_returns_422(self, client, company_token, application):
        past_date, past_time = _past_date_time(days=1)
        rv = schedule(client, company_token, application["id"],
                     interview_date=past_date, interview_time=past_time)
        assert rv.status_code == 422
        assert rv.get_json()["error"] == "VALIDATION_ERROR"

    def test_schedule_overlapping_returns_409(self, client, company_token, application):
        first = schedule(client, company_token, application["id"], round_number=1)
        assert first.status_code == 201

        second = schedule(client, company_token, application["id"], round_number=2)
        assert second.status_code == 409
        assert second.get_json()["error"] == "CONFLICT"

    def test_schedule_non_overlapping_second_round_succeeds(self, client, company_token,
                                                             application):
        first = schedule(client, company_token, application["id"], round_number=1, days_ahead=2)
        assert first.status_code == 201

        second = schedule(client, company_token, application["id"], round_number=2, days_ahead=5)
        assert second.status_code == 201

    def test_schedule_missing_meeting_link_for_online_returns_422(self, client, company_token,
                                                                   application):
        rv = schedule(client, company_token, application["id"], mode="online",
                     meeting_link=None)
        assert rv.status_code == 422

    def test_schedule_missing_venue_for_in_person_returns_422(self, client, company_token,
                                                               application):
        rv = schedule(client, company_token, application["id"], mode="in_person",
                     meeting_link=None, venue=None)
        assert rv.status_code == 422

    def test_schedule_in_person_with_venue_succeeds(self, client, company_token, application):
        rv = schedule(client, company_token, application["id"], mode="in_person",
                     meeting_link=None, venue="Block A, Room 101")
        assert rv.status_code == 201
        assert rv.get_json()["data"]["venue"] == "Block A, Room 101"

    def test_schedule_hybrid_without_link_or_venue_returns_422(self, client, company_token,
                                                                application):
        rv = schedule(client, company_token, application["id"], mode="hybrid",
                     meeting_link=None, venue=None)
        assert rv.status_code == 422

    def test_schedule_wrong_role_returns_403(self, client, student_token, application):
        rv = schedule(client, student_token, application["id"])
        assert rv.status_code == 403

    def test_schedule_unauthenticated_returns_401(self, client, application):
        rv = client.post("/api/interviews/", json={"application_id": application["id"]},
                         content_type="application/json")
        assert rv.status_code == 401


class TestUpdateInterview:

    def test_update_round_name_success(self, client, company_token, interview):
        rv = update_interview_route(client, company_token, interview["id"],
                                    round_name="Technical Round 1")
        assert rv.status_code == 200
        assert rv.get_json()["data"]["round_name"] == "Technical Round 1"

    def test_update_persists_to_database(self, app, client, company_token, interview):
        update_interview_route(client, company_token, interview["id"], duration_minutes=90)
        record = db_interview(app, interview["id"])
        assert record.duration_minutes == 90

    def test_update_reschedule_success(self, client, company_token, interview):
        new_date, new_time = _future_date_time(days=6)
        rv = update_interview_route(
            client, company_token, interview["id"],
            interview_date=new_date, interview_time=new_time,
        )
        assert rv.status_code == 200

    def test_update_reschedule_past_date_returns_422(self, client, company_token, interview):
        past_date, past_time = _past_date_time(days=1)
        rv = update_interview_route(
            client, company_token, interview["id"],
            interview_date=past_date, interview_time=past_time,
        )
        assert rv.status_code == 422

    def test_update_reschedule_overlap_returns_409(self, client, company_token, interview,
                                                    application):
        # A second round on the same application, far enough away not to overlap.
        second = schedule(client, company_token, application["id"], round_number=2, days_ahead=8)
        assert second.status_code == 201

        # Now try to move the second round on top of the first (fixture) interview's slot.
        date_str, time_str = _future_date_time(days=2)
        rv = update_interview_route(
            client, company_token, second.get_json()["data"]["id"],
            interview_date=date_str, interview_time=time_str,
        )
        assert rv.status_code == 409

    def test_update_completed_interview_returns_409(self, app, db, client, company_token,
                                                     interview):
        backdate_interview(app, db, interview["id"])
        complete_interview_route(client, company_token, interview["id"])

        rv = update_interview_route(client, company_token, interview["id"],
                                    round_name="Should not apply")
        assert rv.status_code == 409

    def test_update_cancelled_interview_returns_409(self, client, company_token, interview):
        cancel_interview_route(client, company_token, interview["id"], reason="No longer needed.")

        rv = update_interview_route(client, company_token, interview["id"],
                                    round_name="Should not apply")
        assert rv.status_code == 409

    def test_update_mode_change_without_location_returns_422(self, client, company_token,
                                                              interview):
        rv = update_interview_route(client, company_token, interview["id"], mode="in_person")
        assert rv.status_code == 422

    def test_update_invalid_ownership_returns_403(self, app, db, client, interview):
        rival = create_company(app, db, "rival2@corp.com", "Rival Two")
        rival_token = login(client, rival["email"], rival["password"])

        rv = update_interview_route(client, rival_token, interview["id"], round_name="Hijack")
        assert rv.status_code == 403

    def test_update_nonexistent_interview_returns_404(self, client, company_token):
        rv = update_interview_route(client, company_token, 999999, round_name="X")
        assert rv.status_code == 404

    def test_update_wrong_role_returns_403(self, client, student_token, interview):
        rv = update_interview_route(client, student_token, interview["id"], round_name="X")
        assert rv.status_code == 403

    def test_update_unauthenticated_returns_401(self, client, interview):
        rv = client.put(f"/api/interviews/{interview['id']}", json={"round_name": "X"},
                        content_type="application/json")
        assert rv.status_code == 401


class TestCancelInterview:

    def test_cancel_success_sets_status_and_reason(self, app, client, company_token, interview):
        rv = cancel_interview_route(client, company_token, interview["id"],
                                    reason="Candidate unavailable.")
        assert rv.status_code == 200
        assert rv.get_json()["data"]["status"] == "cancelled"
        assert rv.get_json()["data"]["cancelled_reason"] == "Candidate unavailable."

        record = db_interview(app, interview["id"])
        assert record.status.value == "cancelled"
        assert record.cancelled_reason == "Candidate unavailable."

    def test_cancel_does_not_delete_row(self, app, client, company_token, interview):
        cancel_interview_route(client, company_token, interview["id"], reason="Reschedule needed.")
        record = db_interview(app, interview["id"])
        assert record is not None

    def test_cancel_does_not_modify_application_status(self, app, client, company_token,
                                                        interview, application):
        before = db_application(app, application["id"]).status
        cancel_interview_route(client, company_token, interview["id"])
        after = db_application(app, application["id"]).status
        assert before == after

    def test_cancel_completed_interview_returns_409(self, app, db, client, company_token,
                                                     interview):
        backdate_interview(app, db, interview["id"])
        complete_interview_route(client, company_token, interview["id"])

        rv = cancel_interview_route(client, company_token, interview["id"])
        assert rv.status_code == 409

    def test_cancel_invalid_ownership_returns_403(self, app, db, client, interview):
        rival = create_company(app, db, "rival3@corp.com", "Rival Three")
        rival_token = login(client, rival["email"], rival["password"])

        rv = cancel_interview_route(client, rival_token, interview["id"])
        assert rv.status_code == 403

    def test_cancel_nonexistent_interview_returns_404(self, client, company_token):
        rv = cancel_interview_route(client, company_token, 999999)
        assert rv.status_code == 404

    def test_cancel_wrong_role_returns_403(self, client, student_token, interview):
        rv = cancel_interview_route(client, student_token, interview["id"])
        assert rv.status_code == 403

    def test_cancel_unauthenticated_returns_401(self, client, interview):
        rv = client.delete(f"/api/interviews/{interview['id']}")
        assert rv.status_code == 401


class TestCompleteInterview:

    def test_complete_success_sets_status_and_completed_at(self, app, db, client, company_token,
                                                            interview):
        backdate_interview(app, db, interview["id"])
        rv = complete_interview_route(client, company_token, interview["id"])
        assert rv.status_code == 200
        assert rv.get_json()["data"]["status"] == "completed"
        assert rv.get_json()["data"]["completed_at"] is not None

        record = db_interview(app, interview["id"])
        assert record.status.value == "completed"
        assert record.completed_at is not None

    def test_complete_before_scheduled_time_returns_409(self, client, company_token, interview):
        # interview fixture is scheduled 2 days in the future — not due yet.
        rv = complete_interview_route(client, company_token, interview["id"])
        assert rv.status_code == 409

    def test_complete_already_completed_returns_409(self, app, db, client, company_token,
                                                     interview):
        backdate_interview(app, db, interview["id"])
        complete_interview_route(client, company_token, interview["id"])

        rv = complete_interview_route(client, company_token, interview["id"])
        assert rv.status_code == 409

    def test_complete_cancelled_interview_returns_409(self, client, company_token, interview):
        cancel_interview_route(client, company_token, interview["id"])

        rv = complete_interview_route(client, company_token, interview["id"])
        assert rv.status_code == 409

    def test_complete_invalid_ownership_returns_403(self, app, db, client, interview):
        rival = create_company(app, db, "rival4@corp.com", "Rival Four")
        rival_token = login(client, rival["email"], rival["password"])

        rv = complete_interview_route(client, rival_token, interview["id"])
        assert rv.status_code == 403

    def test_complete_nonexistent_interview_returns_404(self, client, company_token):
        rv = complete_interview_route(client, company_token, 999999)
        assert rv.status_code == 404

    def test_complete_supports_multiple_rounds_independently(self, app, db, client,
                                                              company_token, application,
                                                              interview):
        second = schedule(client, company_token, application["id"], round_number=2, days_ahead=8)
        second_id = second.get_json()["data"]["id"]

        backdate_interview(app, db, interview["id"])
        complete_interview_route(client, company_token, interview["id"])

        # The second round is untouched — still SCHEDULED, still in the future.
        record = db_interview(app, second_id)
        assert record.status.value == "scheduled"


class TestRecordFeedback:

    def test_feedback_stores_score_feedback_notes_result(self, app, client, company_token,
                                                          interview):
        rv = record_feedback_route(
            client, company_token, interview["id"],
            score=8.5, feedback="Strong problem solving.",
            internal_notes="Consider for backend team.", result="pass",
        )
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["score"] == 8.5
        assert body["feedback"] == "Strong problem solving."
        assert body["result"] == "pass"

        record = db_interview(app, interview["id"])
        assert float(record.score) == 8.5
        assert record.feedback == "Strong problem solving."
        assert record.internal_notes == "Consider for backend team."
        assert record.result == "pass"

    def test_feedback_invalid_score_returns_422(self, client, company_token, interview):
        rv = record_feedback_route(client, company_token, interview["id"], score=15)
        assert rv.status_code == 422

    def test_feedback_transitions_application_to_selected(self, app, client, company_token,
                                                           interview, application):
        rv = record_feedback_route(
            client, company_token, interview["id"],
            score=9.0, result="pass", application_status="selected",
        )
        assert rv.status_code == 200

        record = db_application(app, application["id"])
        assert record.status.value == "selected"

    def test_feedback_creates_application_status_history(self, app, client, company_token,
                                                          interview, application):
        record_feedback_route(client, company_token, interview["id"],
                              application_status="selected")
        history = db_history(app, application["id"])
        # interview fixture already logged shortlisted -> interview_scheduled;
        # feedback adds the interview_scheduled -> selected transition on top.
        assert len(history) == 2
        assert history[-1].from_status.value == "interview_scheduled"
        assert history[-1].to_status.value == "selected"

    def test_feedback_transitions_application_to_rejected(self, app, db, client, company_token,
                                                           student_profile, open_job):
        rejected_app = create_shortlisted_application(app, db, student_profile["id"],
                                                       open_job["id"])
        token = company_token  # same company owns open_job
        sched = schedule(client, token, rejected_app["id"])
        interview_id = sched.get_json()["data"]["id"]

        rv = record_feedback_route(client, token, interview_id, result="fail",
                                   application_status="rejected")
        assert rv.status_code == 200

        record = db_application(app, rejected_app["id"])
        assert record.status.value == "rejected"

    def test_feedback_invalid_status_transition_returns_409(self, client, company_token,
                                                             interview):
        record_feedback_route(client, company_token, interview["id"],
                              application_status="selected")

        rv = record_feedback_route(client, company_token, interview["id"],
                                   application_status="selected")
        assert rv.status_code == 409

    def test_feedback_invalid_application_status_value_returns_422(self, client, company_token,
                                                                    interview):
        rv = record_feedback_route(client, company_token, interview["id"],
                                   application_status="not_a_real_status")
        assert rv.status_code == 422

    def test_feedback_invalid_ownership_returns_403(self, app, db, client, interview):
        rival = create_company(app, db, "rival5@corp.com", "Rival Five")
        rival_token = login(client, rival["email"], rival["password"])

        rv = record_feedback_route(client, rival_token, interview["id"], score=7)
        assert rv.status_code == 403

    def test_feedback_nonexistent_interview_returns_404(self, client, company_token):
        rv = record_feedback_route(client, company_token, 999999, score=7)
        assert rv.status_code == 404

    def test_feedback_wrong_role_returns_403(self, client, student_token, interview):
        rv = record_feedback_route(client, student_token, interview["id"], score=7)
        assert rv.status_code == 403


class TestGetCompanyInterviews:

    def test_list_returns_own_company_interviews_only(self, app, db, client, company_token,
                                                       interview, verified_company):
        rival = create_company(app, db, "rival6@corp.com", "Rival Six")
        rival_job = create_job(app, db, rival["company_id"], title="Rival Role")
        other_student = create_student(app, db, "zed@uni.edu", "CS2021200")
        rival_app = create_shortlisted_application(app, db, other_student["student_id"],
                                                    rival_job["id"])
        rival_token = login(client, rival["email"], rival["password"])
        schedule(client, rival_token, rival_app["id"])

        rv = company_interviews_route(client, company_token)
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["id"] == interview["id"]

    def test_list_response_shape(self, client, company_token, interview):
        rv = company_interviews_route(client, company_token)
        data = rv.get_json()["data"]
        for key in ("items", "total", "page", "per_page", "pages"):
            assert key in data

    def test_list_unauthenticated_returns_401(self, client):
        rv = client.get("/api/interviews/company/interviews")
        assert rv.status_code == 401

    def test_list_wrong_role_returns_403(self, client, student_token):
        rv = company_interviews_route(client, student_token)
        assert rv.status_code == 403


# =============================================================================
# STUDENT TESTS
# =============================================================================

class TestGetStudentInterviews:

    def test_list_returns_own_interviews_only(self, app, db, client, student_token, interview):
        other_company = create_company(app, db, "other7@corp.com", "Other Seven")
        other_job = create_job(app, db, other_company["company_id"], title="Other Role")
        other_student = create_student(app, db, "yasmin@uni.edu", "CS2021201")
        other_app = create_shortlisted_application(app, db, other_student["student_id"],
                                                   other_job["id"])
        other_token = login(client, other_company["email"], other_company["password"])
        schedule(client, other_token, other_app["id"])

        rv = student_interviews_route(client, student_token)
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["id"] == interview["id"]

    def test_list_unauthenticated_returns_401(self, client):
        rv = client.get("/api/interviews/student/interviews")
        assert rv.status_code == 401

    def test_list_wrong_role_returns_403(self, client, company_token):
        rv = student_interviews_route(client, company_token)
        assert rv.status_code == 403


class TestGetSingleInterviewStudent:

    def test_student_can_view_own_interview(self, client, student_token, interview):
        rv = get_interview_route(client, student_token, interview["id"])
        assert rv.status_code == 200
        body = rv.get_json()
        assert body["success"] is True
        assert body["data"]["id"] == interview["id"]

    def test_student_cannot_view_others_interview(self, app, db, client, interview):
        other = create_student(app, db, "wendy@uni.edu", "CS2021202")
        other_token = login(client, other["email"], other["password"])

        rv = get_interview_route(client, other_token, interview["id"])
        assert rv.status_code == 403

    def test_get_nonexistent_interview_returns_404(self, client, student_token):
        rv = get_interview_route(client, student_token, 999999)
        assert rv.status_code == 404

    def test_company_can_view_own_interview(self, client, company_token, interview):
        rv = get_interview_route(client, company_token, interview["id"])
        assert rv.status_code == 200

    def test_admin_can_view_any_interview(self, client, admin_token, interview):
        rv = get_interview_route(client, admin_token, interview["id"])
        assert rv.status_code == 200


class TestStudentUnauthorizedActions:

    def test_student_cannot_schedule_interview(self, client, student_token, application):
        rv = schedule(client, student_token, application["id"])
        assert rv.status_code == 403

    def test_student_cannot_update_interview(self, client, student_token, interview):
        rv = update_interview_route(client, student_token, interview["id"], round_name="X")
        assert rv.status_code == 403

    def test_student_cannot_cancel_interview(self, client, student_token, interview):
        rv = cancel_interview_route(client, student_token, interview["id"])
        assert rv.status_code == 403

    def test_student_cannot_complete_interview(self, client, student_token, interview):
        rv = complete_interview_route(client, student_token, interview["id"])
        assert rv.status_code == 403

    def test_student_cannot_record_feedback(self, client, student_token, interview):
        rv = record_feedback_route(client, student_token, interview["id"], score=8)
        assert rv.status_code == 403


# =============================================================================
# ADMIN TESTS
# =============================================================================

class TestAdminSearchInterviews:

    def test_admin_sees_all_interviews(self, app, db, client, admin_token, interview,
                                       verified_company):
        job2 = create_job(app, db, verified_company["id"], title="Second Role")
        student2 = create_student(app, db, "frankie@uni.edu", "CS2021210")
        app2 = create_shortlisted_application(app, db, student2["student_id"], job2["id"])
        company_token2 = login(client, COMPANY_EMAIL, COMPANY_PASSWORD)
        schedule(client, company_token2, app2["id"])

        rv = admin_search_route(client, admin_token)
        assert rv.status_code == 200
        assert rv.get_json()["data"]["total"] == 2

    def test_admin_search_response_shape(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token)
        data = rv.get_json()["data"]
        for key in ("items", "total", "page", "per_page", "pages"):
            assert key in data

    def test_non_admin_blocked_from_search(self, client, company_token):
        rv = admin_search_route(client, company_token)
        assert rv.status_code == 403

    def test_search_unauthenticated_returns_401(self, client):
        rv = client.get("/api/interviews/")
        assert rv.status_code == 401


class TestAdminPagination:

    def _seed_many(self, app, db, client, verified_company, student_profile, count=5):
        token = login(client, COMPANY_EMAIL, COMPANY_PASSWORD)
        for i in range(count):
            job = create_job(app, db, verified_company["id"], title=f"Role {i}")
            s = create_student(app, db, f"pagstudent{i}@uni.edu", f"CS20219{i:02d}")
            a = create_shortlisted_application(app, db, s["student_id"], job["id"])
            schedule(client, token, a["id"], days_ahead=2 + i)

    def test_pagination_limits_results(self, app, db, client, admin_token, verified_company,
                                       student_profile):
        self._seed_many(app, db, client, verified_company, student_profile, count=5)

        rv = admin_search_route(client, admin_token, "page=1&per_page=2")
        body = rv.get_json()["data"]
        assert len(body["items"]) == 2
        assert body["total"] == 5
        assert body["pages"] == 3

    def test_pagination_second_page(self, app, db, client, admin_token, verified_company,
                                    student_profile):
        self._seed_many(app, db, client, verified_company, student_profile, count=5)

        rv = admin_search_route(client, admin_token, "page=2&per_page=2")
        body = rv.get_json()["data"]
        assert body["page"] == 2
        assert len(body["items"]) == 2

    def test_invalid_per_page_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "per_page=9999")
        assert rv.status_code == 422

    def test_invalid_page_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "page=0")
        assert rv.status_code == 422


class TestAdminSorting:

    def _two_interviews(self, app, db, client, verified_company):
        token = login(client, COMPANY_EMAIL, COMPANY_PASSWORD)
        job = create_job(app, db, verified_company["id"], title="Sort Role")
        s1 = create_student(app, db, "sort1@uni.edu", "CS2021301")
        s2 = create_student(app, db, "sort2@uni.edu", "CS2021302")
        a1 = create_shortlisted_application(app, db, s1["student_id"], job["id"])
        a2 = create_shortlisted_application(app, db, s2["student_id"], job["id"])
        schedule(client, token, a1["id"], days_ahead=3)
        schedule(client, token, a2["id"], days_ahead=9)

    def test_sort_by_newest_default(self, app, db, client, admin_token, verified_company):
        self._two_interviews(app, db, client, verified_company)
        rv = admin_search_route(client, admin_token, "sort_by=newest")
        items = rv.get_json()["data"]["items"]
        assert items[0]["created_at"] >= items[-1]["created_at"]

    def test_sort_by_oldest(self, app, db, client, admin_token, verified_company):
        self._two_interviews(app, db, client, verified_company)
        rv = admin_search_route(client, admin_token, "sort_by=oldest")
        items = rv.get_json()["data"]["items"]
        assert items[0]["created_at"] <= items[-1]["created_at"]

    def test_sort_by_upcoming(self, app, db, client, admin_token, verified_company):
        self._two_interviews(app, db, client, verified_company)
        rv = admin_search_route(client, admin_token, "sort_by=upcoming")
        assert rv.status_code == 200
        items = rv.get_json()["data"]["items"]
        assert items[0]["scheduled_at"] <= items[-1]["scheduled_at"]

    def test_sort_by_completed(self, app, db, client, admin_token, company_token, interview):
        backdate_interview(app, db, interview["id"])
        complete_interview_route(client, company_token, interview["id"])

        rv = admin_search_route(client, admin_token, "sort_by=completed")
        assert rv.status_code == 200

    def test_unknown_sort_falls_back_gracefully(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token, "sort_by=totally_bogus")
        assert rv.status_code == 200


class TestAdminFilters:

    def test_filter_by_interview_status(self, app, db, client, admin_token, company_token,
                                        interview):
        backdate_interview(app, db, interview["id"])
        complete_interview_route(client, company_token, interview["id"])

        rv = admin_search_route(client, admin_token, "status=completed")
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["status"] == "completed"

    def test_filter_by_interview_mode(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token, "mode=online")
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_round_number(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token, "round_number=1")
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_student_id(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token, f"student_id={interview['student_id']}")
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_company_id(self, client, admin_token, interview, verified_company):
        rv = admin_search_route(client, admin_token, f"company_id={verified_company['id']}")
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_job_id(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token, f"job_id={interview['job_id']}")
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_application_id(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token,
                                f"application_id={interview['application_id']}")
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_filter_by_scheduled_date_range(self, client, admin_token, interview):
        from urllib.parse import quote
        after = quote(datetime.now(timezone.utc).isoformat())
        before = quote((datetime.now(timezone.utc) + timedelta(days=30)).isoformat())
        rv = admin_search_route(
            client, admin_token, f"scheduled_after={after}&scheduled_before={before}",
        )
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["total"] == 1

    def test_invalid_status_filter_returns_422(self, client, admin_token, interview):
        rv = admin_search_route(client, admin_token, "status=not_a_status")
        assert rv.status_code == 422

    def test_filter_by_nonexistent_job_id_returns_empty(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "job_id=999999")
        assert rv.status_code == 200
        assert rv.get_json()["data"]["total"] == 0


# =============================================================================
# VALIDATION TESTS
# =============================================================================

class TestFutureDateValidation:

    def test_schedule_requires_future_datetime(self, client, company_token, application):
        past_date, past_time = _past_date_time(days=2)
        rv = schedule(client, company_token, application["id"],
                     interview_date=past_date, interview_time=past_time)
        assert rv.status_code == 422

    def test_update_reschedule_requires_future_datetime(self, client, company_token, interview):
        past_date, past_time = _past_date_time(days=2)
        rv = update_interview_route(client, company_token, interview["id"],
                                    interview_date=past_date, interview_time=past_time)
        assert rv.status_code == 422


class TestMeetingLinkValidation:

    def test_online_mode_requires_meeting_link_on_schedule(self, client, company_token,
                                                            application):
        rv = schedule(client, company_token, application["id"], mode="online",
                     meeting_link=None)
        assert rv.status_code == 422

    def test_invalid_url_format_rejected(self, client, company_token, application):
        date_str, time_str = _future_date_time(days=2)
        body = {
            "application_id": application["id"], "mode": "online",
            "interview_date": date_str, "interview_time": time_str,
            "meeting_link": "not-a-valid-url",
        }
        rv = client.post("/api/interviews/", json=body, headers=auth(company_token),
                         content_type="application/json")
        assert rv.status_code == 422


class TestVenueValidation:

    def test_in_person_mode_requires_venue_on_schedule(self, client, company_token, application):
        rv = schedule(client, company_token, application["id"], mode="in_person",
                     meeting_link=None, venue=None)
        assert rv.status_code == 422

    def test_blank_venue_rejected(self, client, company_token, application):
        date_str, time_str = _future_date_time(days=2)
        body = {
            "application_id": application["id"], "mode": "in_person",
            "interview_date": date_str, "interview_time": time_str,
            "venue": "   ",
        }
        rv = client.post("/api/interviews/", json=body, headers=auth(company_token),
                         content_type="application/json")
        assert rv.status_code == 422


class TestInvalidIds:

    def test_get_interview_non_integer_id_returns_404(self, client, student_token):
        rv = client.get("/api/interviews/not-an-id", headers=auth(student_token))
        assert rv.status_code == 404   # Flask <int:> converter rejects the route

    def test_update_nonexistent_interview_returns_404(self, client, company_token):
        rv = update_interview_route(client, company_token, 999999, round_name="X")
        assert rv.status_code == 404

    def test_complete_nonexistent_interview_returns_404(self, client, company_token):
        rv = complete_interview_route(client, company_token, 999999)
        assert rv.status_code == 404

    def test_feedback_nonexistent_interview_returns_404(self, client, company_token):
        rv = record_feedback_route(client, company_token, 999999, score=5)
        assert rv.status_code == 404

    def test_schedule_with_zero_application_id_returns_422(self, client, company_token):
        date_str, time_str = _future_date_time(days=2)
        rv = client.post(
            "/api/interviews/",
            json={"application_id": 0, "mode": "online",
                 "interview_date": date_str, "interview_time": time_str,
                 "meeting_link": "https://meet.example.com/x"},
            headers=auth(company_token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_schedule_with_negative_application_id_returns_422(self, client, company_token):
        date_str, time_str = _future_date_time(days=2)
        rv = client.post(
            "/api/interviews/",
            json={"application_id": -5, "mode": "online",
                 "interview_date": date_str, "interview_time": time_str,
                 "meeting_link": "https://meet.example.com/x"},
            headers=auth(company_token), content_type="application/json",
        )
        assert rv.status_code == 422


class TestWrongRole:

    def test_company_cannot_view_student_interviews_endpoint(self, client, company_token):
        rv = student_interviews_route(client, company_token)
        assert rv.status_code == 403

    def test_student_cannot_view_company_interviews_endpoint(self, client, student_token):
        rv = company_interviews_route(client, student_token)
        assert rv.status_code == 403

    def test_company_cannot_search_all_interviews(self, client, company_token):
        rv = admin_search_route(client, company_token)
        assert rv.status_code == 403

    def test_student_cannot_search_all_interviews(self, client, student_token):
        rv = admin_search_route(client, student_token)
        assert rv.status_code == 403


class TestUnauthorized:

    def test_schedule_without_token_returns_401(self, client, application):
        rv = client.post("/api/interviews/", json={"application_id": application["id"]},
                         content_type="application/json")
        assert rv.status_code == 401

    def test_get_interview_without_token_returns_401(self, client, interview):
        rv = client.get(f"/api/interviews/{interview['id']}")
        assert rv.status_code == 401

    def test_update_without_token_returns_401(self, client, interview):
        rv = client.put(f"/api/interviews/{interview['id']}", json={"round_name": "X"},
                        content_type="application/json")
        assert rv.status_code == 401

    def test_cancel_without_token_returns_401(self, client, interview):
        rv = client.delete(f"/api/interviews/{interview['id']}")
        assert rv.status_code == 401

    def test_complete_without_token_returns_401(self, client, interview):
        rv = client.patch(f"/api/interviews/{interview['id']}/complete")
        assert rv.status_code == 401

    def test_feedback_without_token_returns_401(self, client, interview):
        rv = client.patch(f"/api/interviews/{interview['id']}/feedback",
                          json={"score": 8}, content_type="application/json")
        assert rv.status_code == 401

    def test_invalid_token_returns_422(self, client, interview):
        rv = client.get(f"/api/interviews/{interview['id']}",
                        headers={"Authorization": "Bearer garbage-token"})
        assert rv.status_code == 422


class TestApplicationHistoryCreation:

    def test_schedule_and_feedback_together_build_full_trail(self, app, client, company_token,
                                                              application):
        sched = schedule(client, company_token, application["id"])
        interview_id = sched.get_json()["data"]["id"]

        record_feedback_route(client, company_token, interview_id, score=9,
                              result="pass", application_status="selected")

        history = db_history(app, application["id"])
        transitions = [h.to_status.value for h in history]
        assert transitions == ["interview_scheduled", "selected"]

    def test_cancel_does_not_add_application_history(self, app, client, company_token,
                                                      interview, application):
        before_count = len(db_history(app, application["id"]))
        cancel_interview_route(client, company_token, interview["id"])
        after_count = len(db_history(app, application["id"]))
        assert before_count == after_count
