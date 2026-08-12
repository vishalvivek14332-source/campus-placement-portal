"""
Company endpoint tests.

Covers:
  - GET  /me                      own profile
  - PATCH /me                     profile update (identity / metadata)
  - PATCH /me/contact             HR contact update
  - POST  /me/logo                logo upload (valid, wrong type, no file)
  - DELETE /me/logo               logo delete
  - GET  /me/dashboard            dashboard summary
  - GET  /                        admin list + filters
  - GET  /:id                     admin & company-owner lookup
  - POST /:id/verify              admin verify
  - POST /:id/unverify            admin unverify
  - POST /:id/activate            admin activate
  - POST /:id/deactivate          admin deactivate
  - Role guards throughout

SQLite in-memory + temp upload directory.
"""

import io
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
    application.config["UPLOAD_FOLDER"] = tempfile.mkdtemp()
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

COMPANY_REG = {
    "email":        "hr@acme.com",
    "password":     "CompanyPass1",
    "first_name":   "Jane",
    "last_name":    "Recruiter",
    "company_name": "Acme Corp",
    "industry":     "Technology",
    "website":      "https://acme.com",
}

STUDENT_REG = {
    "email":       "student@uni.edu",
    "password":    "StudentPass1",
    "first_name":  "Bob",
    "last_name":   "Student",
    "roll_number": "CS2021001",
    "department":  "CSE",
    "degree":      "B.Tech",
    "batch_year":  2025,
}


def register_and_login_company(client, payload=None):
    p = payload or COMPANY_REG
    client.post("/api/auth/register/company", json=p,
                content_type="application/json")
    rv = client.post("/api/auth/login",
                     json={"email": p["email"], "password": p["password"]},
                     content_type="application/json")
    return rv.get_json()["data"]["access_token"]


def register_and_login_student(client):
    client.post("/api/auth/register/student", json=STUDENT_REG,
                content_type="application/json")
    rv = client.post("/api/auth/login",
                     json={"email": STUDENT_REG["email"],
                           "password": STUDENT_REG["password"]},
                     content_type="application/json")
    return rv.get_json()["data"]["access_token"]


def seed_admin(app):
    with app.app_context():
        from app.models.user import User
        from app.models.enums import UserRole
        if User.query.filter_by(email="admin@portal.edu").first():
            return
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


def get_company_id(app):
    with app.app_context():
        from app.models.company import Company
        c = Company.query.first()
        return c.id if c else None


def make_png():
    import base64
    b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwADhQGAWjR9awAAAABJRU5ErkJggg=="
    return io.BytesIO(base64.b64decode(b64))


# ---------------------------------------------------------------------------
# GET /api/companies/me
# ---------------------------------------------------------------------------

class TestGetMyProfile:

    def test_success(self, client):
        token = register_and_login_company(client)
        rv = client.get("/api/companies/me", headers=auth(token))
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert data["name"] == "Acme Corp"
        assert data["user"]["email"] == COMPANY_REG["email"]
        assert data["is_verified"] is False   # starts unverified

    def test_unauthenticated_blocked(self, client):
        rv = client.get("/api/companies/me")
        assert rv.status_code == 401

    def test_student_blocked(self, client):
        token = register_and_login_student(client)
        rv = client.get("/api/companies/me", headers=auth(token))
        assert rv.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/companies/me
# ---------------------------------------------------------------------------

class TestUpdateProfile:

    def test_update_identity_fields(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me",
            json={
                "description": "We build great software.",
                "company_size": "51-200",
                "founded_year": 2010,
                "city": "Bangalore",
                "country": "India",
            },
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert data["description"] == "We build great software."
        assert data["company_size"] == "51-200"
        assert data["city"] == "Bangalore"

    def test_invalid_company_size_rejected(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me",
            json={"company_size": "huge"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_invalid_linkedin_domain_rejected(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me",
            json={"linkedin_url": "https://notlinkedin.com/company/acme"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_invalid_founded_year_rejected(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me",
            json={"founded_year": 1700},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_empty_body_rejected(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me", json={},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 400

    def test_non_json_body_rejected(self, client):
        token = register_and_login_company(client)
        rv = client.patch("/api/companies/me", data="name=Acme", headers=auth(token))
        assert rv.status_code == 400


# ---------------------------------------------------------------------------
# PATCH /api/companies/me/contact
# ---------------------------------------------------------------------------

class TestUpdateContact:

    def test_update_hr_details(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me/contact",
            json={
                "hr_name":  "Alice HR",
                "hr_email": "alice@acme.com",
                "hr_phone": "+91 9876543210",
            },
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert data["hr_name"] == "Alice HR"
        assert data["hr_email"] == "alice@acme.com"

    def test_update_own_phone(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me/contact",
            json={"phone": "+91 9000000000"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200

    def test_invalid_phone_format(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me/contact",
            json={"hr_phone": "abc-not-a-phone"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_invalid_hr_email(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me/contact",
            json={"hr_email": "not-an-email"},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 422

    def test_empty_body_rejected(self, client):
        token = register_and_login_company(client)
        rv = client.patch(
            "/api/companies/me/contact", json={},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 400


# ---------------------------------------------------------------------------
# POST /api/companies/me/logo
# ---------------------------------------------------------------------------

class TestLogoUpload:

    def test_upload_valid_png(self, client):
        token = register_and_login_company(client)
        data = {"logo": (make_png(), "logo.png", "image/png")}
        rv = client.post(
            "/api/companies/me/logo",
            data=data, content_type="multipart/form-data",
            headers=auth(token),
        )
        assert rv.status_code == 200
        assert "logo_url" in rv.get_json()["data"]

    def test_upload_invalid_type_rejected(self, client):
        token = register_and_login_company(client)
        data = {"logo": (io.BytesIO(b"fake"), "logo.bmp", "image/bmp")}
        rv = client.post(
            "/api/companies/me/logo",
            data=data, content_type="multipart/form-data",
            headers=auth(token),
        )
        assert rv.status_code == 400

    def test_no_file_returns_400(self, client):
        token = register_and_login_company(client)
        rv = client.post(
            "/api/companies/me/logo",
            data={}, content_type="multipart/form-data",
            headers=auth(token),
        )
        assert rv.status_code == 400

    def test_wrong_field_name_rejected(self, client):
        token = register_and_login_company(client)
        data = {"image": (make_png(), "logo.png", "image/png")}
        rv = client.post(
            "/api/companies/me/logo",
            data=data, content_type="multipart/form-data",
            headers=auth(token),
        )
        assert rv.status_code == 400

    def test_unauthenticated_blocked(self, client):
        data = {"logo": (make_png(), "logo.png", "image/png")}
        rv = client.post(
            "/api/companies/me/logo",
            data=data, content_type="multipart/form-data",
        )
        assert rv.status_code == 401

    def test_student_blocked(self, client):
        token = register_and_login_student(client)
        data = {"logo": (make_png(), "logo.png", "image/png")}
        rv = client.post(
            "/api/companies/me/logo",
            data=data, content_type="multipart/form-data",
            headers=auth(token),
        )
        assert rv.status_code == 403


# ---------------------------------------------------------------------------
# DELETE /api/companies/me/logo
# ---------------------------------------------------------------------------

class TestLogoDelete:

    def test_delete_after_upload(self, client):
        token = register_and_login_company(client)
        # upload first
        client.post(
            "/api/companies/me/logo",
            data={"logo": (make_png(), "logo.png", "image/png")},
            content_type="multipart/form-data", headers=auth(token),
        )
        rv = client.delete("/api/companies/me/logo", headers=auth(token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["logo_url"] is None

    def test_delete_when_no_logo_is_idempotent(self, client):
        token = register_and_login_company(client)
        rv = client.delete("/api/companies/me/logo", headers=auth(token))
        assert rv.status_code == 200

    def test_unauthenticated_blocked(self, client):
        rv = client.delete("/api/companies/me/logo")
        assert rv.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/companies/me/dashboard
# ---------------------------------------------------------------------------

class TestDashboard:

    def test_dashboard_returns_expected_keys(self, client):
        token = register_and_login_company(client)
        rv = client.get("/api/companies/me/dashboard", headers=auth(token))
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert "company" in data
        assert "jobs" in data
        assert "applications" in data
        assert "recent_jobs" in data

    def test_dashboard_job_counts_zero_on_fresh_account(self, client):
        token = register_and_login_company(client)
        rv = client.get("/api/companies/me/dashboard", headers=auth(token))
        jobs = rv.get_json()["data"]["jobs"]
        assert jobs["total"] == 0
        assert jobs["open"]  == 0
        assert jobs["draft"] == 0

    def test_dashboard_application_total_is_int(self, client):
        token = register_and_login_company(client)
        rv = client.get("/api/companies/me/dashboard", headers=auth(token))
        apps = rv.get_json()["data"]["applications"]
        assert isinstance(apps["total"], int)
        assert isinstance(apps["by_status"], dict)

    def test_student_blocked_from_dashboard(self, client):
        token = register_and_login_student(client)
        rv = client.get("/api/companies/me/dashboard", headers=auth(token))
        assert rv.status_code == 403

    def test_unauthenticated_blocked(self, client):
        rv = client.get("/api/companies/me/dashboard")
        assert rv.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/companies/  (admin list)
# ---------------------------------------------------------------------------

class TestListCompanies:

    def test_admin_can_list(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        token = login_admin(client)
        rv = client.get("/api/companies/", headers=auth(token))
        assert rv.status_code == 200
        data = rv.get_json()["data"]
        assert "items" in data
        assert data["total"] >= 1

    def test_company_user_blocked(self, client, app):
        seed_admin(app)
        token = register_and_login_company(client)
        rv = client.get("/api/companies/", headers=auth(token))
        assert rv.status_code == 403

    def test_student_blocked(self, client):
        token = register_and_login_student(client)
        rv = client.get("/api/companies/", headers=auth(token))
        assert rv.status_code == 403

    def test_pagination_defaults(self, client, app):
        seed_admin(app)
        token = login_admin(client)
        rv = client.get("/api/companies/?per_page=5", headers=auth(token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["per_page"] == 5

    def test_filter_by_industry(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        token = login_admin(client)
        rv = client.get("/api/companies/?industry=Technology", headers=auth(token))
        assert rv.status_code == 200
        for item in rv.get_json()["data"]["items"]:
            assert "technology" in (item.get("industry") or "").lower()

    def test_filter_by_is_verified_false(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        token = login_admin(client)
        rv = client.get("/api/companies/?is_verified=false", headers=auth(token))
        assert rv.status_code == 200
        for item in rv.get_json()["data"]["items"]:
            assert item["is_verified"] is False

    def test_search_by_name(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        token = login_admin(client)
        rv = client.get("/api/companies/?search=Acme", headers=auth(token))
        items = rv.get_json()["data"]["items"]
        assert any("Acme" in i["name"] for i in items)

    def test_invalid_per_page(self, client, app):
        seed_admin(app)
        token = login_admin(client)
        rv = client.get("/api/companies/?per_page=999", headers=auth(token))
        assert rv.status_code == 422


# ---------------------------------------------------------------------------
# GET /api/companies/:id
# ---------------------------------------------------------------------------

class TestGetCompanyById:

    def test_admin_can_get_any_company(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        token = login_admin(client)
        rv = client.get(f"/api/companies/{cid}", headers=auth(token))
        assert rv.status_code == 200
        assert rv.get_json()["data"]["id"] == cid

    def test_company_can_get_own_profile(self, client, app):
        token = register_and_login_company(client)
        cid = get_company_id(app)
        rv = client.get(f"/api/companies/{cid}", headers=auth(token))
        assert rv.status_code == 200

    def test_company_cannot_get_other_company(self, client, app):
        # Register first company
        token1 = register_and_login_company(client)
        cid1 = get_company_id(app)
        # Register a second company
        second = {**COMPANY_REG, "email": "other@corp.com"}
        token2 = register_and_login_company(client, second)
        rv = client.get(f"/api/companies/{cid1}", headers=auth(token2))
        # Should be forbidden since it's a different company
        assert rv.status_code in (403, 404)

    def test_nonexistent_company_returns_404(self, client, app):
        seed_admin(app)
        token = login_admin(client)
        rv = client.get("/api/companies/99999", headers=auth(token))
        assert rv.status_code == 404

    def test_student_blocked(self, client, app):
        register_and_login_company(client)
        cid = get_company_id(app)
        token = register_and_login_student(client)
        rv = client.get(f"/api/companies/{cid}", headers=auth(token))
        assert rv.status_code == 403


# ---------------------------------------------------------------------------
# POST /api/companies/:id/verify
# ---------------------------------------------------------------------------

class TestVerifyCompany:

    def test_admin_can_verify(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        token = login_admin(client)
        rv = client.post(
            f"/api/companies/{cid}/verify",
            json={"reason": "Documents verified."},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert rv.get_json()["data"]["is_verified"] is True

    def test_verify_without_reason_body(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        token = login_admin(client)
        rv = client.post(
            f"/api/companies/{cid}/verify",
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200

    def test_double_verify_returns_409(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        token = login_admin(client)
        client.post(f"/api/companies/{cid}/verify", headers=auth(token),
                    content_type="application/json")
        rv = client.post(f"/api/companies/{cid}/verify", headers=auth(token),
                         content_type="application/json")
        assert rv.status_code == 409

    def test_company_user_cannot_verify(self, client, app):
        register_and_login_company(client)
        cid = get_company_id(app)
        token = register_and_login_company(client)
        rv = client.post(f"/api/companies/{cid}/verify", headers=auth(token),
                         content_type="application/json")
        assert rv.status_code == 403

    def test_verify_nonexistent_returns_404(self, client, app):
        seed_admin(app)
        token = login_admin(client)
        rv = client.post("/api/companies/99999/verify", headers=auth(token),
                         content_type="application/json")
        assert rv.status_code == 404


# ---------------------------------------------------------------------------
# POST /api/companies/:id/unverify
# ---------------------------------------------------------------------------

class TestUnverifyCompany:

    def _verify_first(self, client, app, token, cid):
        client.post(f"/api/companies/{cid}/verify", headers=auth(token),
                    content_type="application/json")

    def test_admin_can_unverify(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        admin_token = login_admin(client)
        self._verify_first(client, app, admin_token, cid)

        rv = client.post(
            f"/api/companies/{cid}/unverify",
            json={"reason": "Fraudulent documents."},
            headers=auth(admin_token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert rv.get_json()["data"]["is_verified"] is False

    def test_unverify_already_unverified_returns_409(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        token = login_admin(client)
        rv = client.post(f"/api/companies/{cid}/unverify", headers=auth(token),
                         content_type="application/json")
        assert rv.status_code == 409


# ---------------------------------------------------------------------------
# POST /api/companies/:id/deactivate  &  /activate
# ---------------------------------------------------------------------------

class TestActivateDeactivate:

    def test_admin_can_deactivate(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        token = login_admin(client)

        rv = client.post(
            f"/api/companies/{cid}/deactivate",
            json={"reason": "Policy violation."},
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert rv.get_json()["data"]["is_active"] is False

    def test_admin_can_activate(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        token = login_admin(client)

        # Deactivate first
        client.post(f"/api/companies/{cid}/deactivate", headers=auth(token),
                    content_type="application/json")

        rv = client.post(
            f"/api/companies/{cid}/activate",
            headers=auth(token), content_type="application/json",
        )
        assert rv.status_code == 200
        assert rv.get_json()["data"]["is_active"] is True

    def test_deactivated_company_cannot_login(self, client, app):
        seed_admin(app)
        register_and_login_company(client)
        cid = get_company_id(app)
        admin_token = login_admin(client)

        client.post(f"/api/companies/{cid}/deactivate", headers=auth(admin_token),
                    content_type="application/json")

        rv = client.post("/api/auth/login",
                         json={"email": COMPANY_REG["email"],
                               "password": COMPANY_REG["password"]},
                         content_type="application/json")
        assert rv.status_code == 403

    def test_company_user_cannot_deactivate(self, client, app):
        register_and_login_company(client)
        cid = get_company_id(app)
        token = register_and_login_company(client)
        rv = client.post(f"/api/companies/{cid}/deactivate", headers=auth(token),
                         content_type="application/json")
        assert rv.status_code == 403
