"""
Student endpoint tests.

Covers:
  - GET  /me                    (own profile)
  - PATCH /me                   (personal update)
  - PATCH /me/academic          (academic update)
  - PATCH /me/skills            (skills replace)
  - PATCH /me/links             (bulk link update)
  - PATCH /me/github|linkedin|portfolio  (individual links)
  - PATCH /me/projects          (project list replace)
  - POST  /me/resume            (file upload)
  - DELETE /me/resume           (file delete)
  - POST  /me/profile-picture   (file upload)
  - GET   /                     (admin list)
  - GET   /:id                  (admin/company lookup)
  - Role guards: company/admin blocked from student-only routes

Uses SQLite in-memory + tmp file system for upload directories.
"""

import io
import os
import pytest
import tempfile

from app import create_app
from app.extensions import db as _db


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    application = create_app("testing")
    application.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    application.config["JWT_ACCESS_TOKEN_EXPIRES"] = False
    # Redirect uploads to a temp dir so tests don't write to the repo
    tmp = tempfile.mkdtemp()
    application.config["UPLOAD_FOLDER"] = tmp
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
# Helpers
# ---------------------------------------------------------------------------

STUDENT_REG = {
    "email":       "alice@uni.edu",
    "password":    "SecurePass1",
    "first_name":  "Alice",
    "last_name":   "Smith",
    "roll_number": "CS2021001",
    "department":  "CSE",
    "degree":      "B.Tech",
    "batch_year":  2025,
    "cgpa":        8.5,
}

COMPANY_REG = {
    "email":        "hr@corp.com",
    "password":     "CompanyPass1",
    "first_name":   "Bob",
    "last_name":    "Builder",
    "company_name": "Test Corp",
}


def register_and_login_student(client, payload=None):
    payload = payload or STUDENT_REG
    client.post("/api/auth/register/student", json=payload,
                content_type="application/json")
    rv = client.post("/api/auth/login",
                     json={"email": payload["email"], "password": payload["password"]},
                     content_type="application/json")
    return rv.get_json()["data"]["access_token"]


def register_and_login_company(client):
    client.post("/api/auth/register/company", json=COMPANY_REG,
                content_type="application/json")
    rv = client.post("/api/auth/login",
                     json={"email": COMPANY_REG["email"],
                           "password": COMPANY_REG["password"]},
                     content_type="application/json")
    return rv.get_json()["data"]["access_token"]


def seed_admin(db, app):
    with app.app_context():
        from app.models.user import User
        from app.models.enums import UserRole
        admin = User(email="admin@portal.edu", first_name="Admin",
                     last_name="User", role=UserRole.ADMIN,
                     is_active=True, is_verified=True)
        admin.set_password("AdminPass1")
        _db.session.add(admin)
        _db.session.commit()


def login_admin(client):
    rv = client.post("/api/auth/login/admin",
                     json={"email": "admin@portal.edu", "password": "AdminPass1"},
                     content_type="application/json")
    return rv.get_json()["data"]["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def make_pdf():
    """Minimal fake PDF bytes."""
    return io.BytesIO(b"%PDF-1.4 fake pdf content for testing purposes")


def make_png():
    """1×1 white PNG."""
    import base64
    png_b64 = (
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwADhQGAWjR9awAAAABJRU5ErkJggg=="
    )
    return io.BytesIO(base64.b64decode(png_b64))


# ---------------------------------------------------------------------------
# GET /api/students/me
# ---------------------------------------------------------------------------

class TestGetMyProfile:

    def test_success(self, client):
        token = register_and_login_student(client)
        rv = client.get("/api/students/me", headers=auth(token))
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert data["student"]["roll_number"] == "CS2021001"
        assert data["user"]["email"] == STUDENT_REG["email"]

    def test_unauthenticated(self, client):
        rv = client.get("/api/students/me")
        assert rv.status_code == 401

    def test_company_blocked(self, client):
        token = register_and_login_company(client)
        rv = client.get("/api/students/me", headers=auth(token))
        assert rv.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/students/me
# ---------------------------------------------------------------------------

class TestUpdateProfile:

    def test_update_personal_fields(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me",
            json={"first_name": "Alicia", "city": "Bangalore", "about": "Hello world"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert data["user"]["first_name"] == "Alicia"
        assert data["student"]["city"] == "Bangalore"
        assert data["student"]["about"] == "Hello world"

    def test_invalid_pincode(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me",
            json={"pincode": "ABC"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_invalid_gender(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me",
            json={"gender": "unknown"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_empty_body(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me", json={},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 400


# ---------------------------------------------------------------------------
# PATCH /api/students/me/academic
# ---------------------------------------------------------------------------

class TestUpdateAcademic:

    def test_update_cgpa_and_backlogs(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/academic",
            json={"cgpa": 9.1, "backlogs": 0, "tenth_percentage": 92.5},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        s = rv.get_json()["data"]["student"]
        assert s["cgpa"] == 9.1
        assert s["backlogs"] == 0
        assert s["tenth_percentage"] == 92.5

    def test_invalid_cgpa_over_10(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/academic",
            json={"cgpa": 11.0},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_negative_backlogs_rejected(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/academic",
            json={"backlogs": -1},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422


# ---------------------------------------------------------------------------
# PATCH /api/students/me/skills
# ---------------------------------------------------------------------------

class TestUpdateSkills:

    def test_replace_skills(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/skills",
            json={"skills": ["Python", "Flask", "React"]},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert rv.get_json()["data"]["skills"] == ["Python", "Flask", "React"]

    def test_empty_list_clears_skills(self, client):
        token = register_and_login_student(client)
        client.patch("/api/students/me/skills",
                     json={"skills": ["Python"]},
                     headers=auth(token), content_type="application/json")
        rv = client.patch("/api/students/me/skills",
                          json={"skills": []},
                          headers=auth(token), content_type="application/json")
        assert rv.status_code == 200
        assert rv.get_json()["data"]["skills"] == []

    def test_duplicate_skills_rejected(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/skills",
            json={"skills": ["python", "Python"]},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_missing_skills_field(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/skills",
            json={},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422


# ---------------------------------------------------------------------------
# PATCH /api/students/me/links
# ---------------------------------------------------------------------------

class TestUpdateLinks:

    def test_update_all_links(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/links",
            json={
                "linkedin_url":  "https://linkedin.com/in/alice",
                "github_url":    "https://github.com/alice",
                "portfolio_url": "https://alice.dev",
            },
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert "linkedin.com" in data["linkedin_url"]
        assert "github.com"   in data["github_url"]

    def test_invalid_linkedin_domain(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/links",
            json={"linkedin_url": "https://notlinkedin.com/alice"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_invalid_github_domain(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/links",
            json={"github_url": "https://gitlab.com/alice"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422


# ---------------------------------------------------------------------------
# PATCH /api/students/me/github | linkedin | portfolio
# ---------------------------------------------------------------------------

class TestIndividualLinks:

    def test_github_update(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/github",
            json={"github_url": "https://github.com/alice-dev"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert "github.com/alice-dev" in rv.get_json()["data"]["github_url"]

    def test_linkedin_update(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/linkedin",
            json={"linkedin_url": "https://linkedin.com/in/alice-dev"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200

    def test_portfolio_update(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/portfolio",
            json={"portfolio_url": "https://alicedev.io"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert "alicedev.io" in rv.get_json()["data"]["portfolio_url"]


# ---------------------------------------------------------------------------
# PATCH /api/students/me/projects
# ---------------------------------------------------------------------------

class TestUpdateProjects:

    def test_add_projects(self, client):
        token = register_and_login_student(client)
        projects = [
            {
                "title": "Portfolio Website",
                "description": "My personal site",
                "tech_stack": ["React", "Tailwind"],
                "github_url": "https://github.com/alice/portfolio",
                "is_ongoing": False,
                "start_date": "2023-01-01",
                "end_date": "2023-03-01",
            }
        ]
        rv = client.patch(
            "/api/students/me/projects",
            json={"projects": projects},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        result = rv.get_json()["data"]["projects"]
        assert len(result) == 1
        assert result[0]["title"] == "Portfolio Website"

    def test_clear_projects(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/projects",
            json={"projects": []},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert rv.get_json()["data"]["projects"] == []

    def test_invalid_end_before_start(self, client):
        token = register_and_login_student(client)
        rv = client.patch(
            "/api/students/me/projects",
            json={"projects": [{
                "title": "Test", "start_date": "2023-06-01", "end_date": "2023-01-01"
            }]},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422


# ---------------------------------------------------------------------------
# POST /api/students/me/resume
# ---------------------------------------------------------------------------

class TestResumeUpload:

    def test_upload_valid_pdf(self, client):
        token = register_and_login_student(client)
        data = {"resume": (make_pdf(), "resume.pdf", "application/pdf")}
        rv = client.post("/api/students/me/resume",
                         data=data, content_type="multipart/form-data",
                         headers=auth(token))
        assert rv.status_code == 200
        assert "resume_url" in rv.get_json()["data"]

    def test_upload_wrong_type_rejected(self, client):
        token = register_and_login_student(client)
        data = {"resume": (io.BytesIO(b"fake txt"), "resume.txt", "text/plain")}
        rv = client.post("/api/students/me/resume",
                         data=data, content_type="multipart/form-data",
                         headers=auth(token))
        assert rv.status_code == 400

    def test_no_file_returns_400(self, client):
        token = register_and_login_student(client)
        rv = client.post("/api/students/me/resume",
                         data={}, content_type="multipart/form-data",
                         headers=auth(token))
        assert rv.status_code == 400

    def test_unauthenticated_blocked(self, client):
        data = {"resume": (make_pdf(), "resume.pdf", "application/pdf")}
        rv = client.post("/api/students/me/resume",
                         data=data, content_type="multipart/form-data")
        assert rv.status_code == 401


# ---------------------------------------------------------------------------
# DELETE /api/students/me/resume
# ---------------------------------------------------------------------------

class TestResumeDelete:

    def test_delete_after_upload(self, client):
        token = register_and_login_student(client)
        client.post("/api/students/me/resume",
                    data={"resume": (make_pdf(), "resume.pdf", "application/pdf")},
                    content_type="multipart/form-data", headers=auth(token))
        rv = client.delete("/api/students/me/resume", headers=auth(token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["resume_url"] is None

    def test_delete_when_no_resume(self, client):
        token = register_and_login_student(client)
        rv = client.delete("/api/students/me/resume", headers=auth(token))
        assert rv.status_code == 200     # idempotent


# ---------------------------------------------------------------------------
# POST /api/students/me/profile-picture
# ---------------------------------------------------------------------------

class TestProfilePictureUpload:

    def test_upload_valid_png(self, client):
        token = register_and_login_student(client)
        data = {"picture": (make_png(), "photo.png", "image/png")}
        rv = client.post("/api/students/me/profile-picture",
                         data=data, content_type="multipart/form-data",
                         headers=auth(token))
        assert rv.status_code == 200
        assert "profile_picture_url" in rv.get_json()["data"]

    def test_upload_wrong_type_rejected(self, client):
        token = register_and_login_student(client)
        data = {"picture": (io.BytesIO(b"fake"), "photo.bmp", "image/bmp")}
        rv = client.post("/api/students/me/profile-picture",
                         data=data, content_type="multipart/form-data",
                         headers=auth(token))
        assert rv.status_code == 400

    def test_no_file_returns_400(self, client):
        token = register_and_login_student(client)
        rv = client.post("/api/students/me/profile-picture",
                         data={}, content_type="multipart/form-data",
                         headers=auth(token))
        assert rv.status_code == 400


# ---------------------------------------------------------------------------
# GET /api/students/  (admin list)
# ---------------------------------------------------------------------------

class TestListStudents:

    def test_admin_can_list(self, client, db, app):
        seed_admin(db, app)
        register_and_login_student(client)
        token = login_admin(client)
        rv = client.get("/api/students/", headers=auth(token))
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert "items" in data
        assert data["total"] >= 1

    def test_student_blocked_from_list(self, client):
        token = register_and_login_student(client)
        rv = client.get("/api/students/", headers=auth(token))
        assert rv.status_code == 403

    def test_pagination_params(self, client, db, app):
        seed_admin(db, app)
        token = login_admin(client)
        rv = client.get("/api/students/?page=1&per_page=5", headers=auth(token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["per_page"] == 5

    def test_search_filter(self, client, db, app):
        seed_admin(db, app)
        register_and_login_student(client)
        token = login_admin(client)
        rv = client.get("/api/students/?search=Alice", headers=auth(token))
        assert rv.status_code == 200
        items = rv.get_json()["data"]["items"]
        assert any("Alice" in i["user"]["full_name"] for i in items)


# ---------------------------------------------------------------------------
# GET /api/students/:id  (admin or company)
# ---------------------------------------------------------------------------

class TestGetStudentById:

    def _get_student_id(self, client, db, app):
        register_and_login_student(client)
        with app.app_context():
            from app.models.student import Student
            s = Student.query.first()
            return s.id

    def test_admin_can_get_student(self, client, db, app):
        sid = self._get_student_id(client, db, app)
        seed_admin(db, app)
        token = login_admin(client)
        rv = client.get(f"/api/students/{sid}", headers=auth(token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["student"]["id"] == sid

    def test_company_can_get_student(self, client, db, app):
        sid = self._get_student_id(client, db, app)
        token = register_and_login_company(client)
        rv = client.get(f"/api/students/{sid}", headers=auth(token))
        assert rv.status_code == 200

    def test_student_blocked(self, client, db, app):
        sid = self._get_student_id(client, db, app)
        token = register_and_login_student(
            client,
            {**STUDENT_REG, "email": "other@uni.edu", "roll_number": "CS2021002"},
        )
        rv = client.get(f"/api/students/{sid}", headers=auth(token))
        assert rv.status_code == 403

    def test_nonexistent_student(self, client, db, app):
        seed_admin(db, app)
        token = login_admin(client)
        rv = client.get("/api/students/99999", headers=auth(token))
        assert rv.status_code == 404
