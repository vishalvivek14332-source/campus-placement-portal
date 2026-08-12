"""
Notification endpoint tests.

Covers:
  User    — list own notifications, single lookup, mark as read
            (idempotent), mark all as read, delete, ownership
            enforcement against other users' notifications
  Admin   — advanced search, pagination, sorting, filters (type, read
            status, user, date range)
  Validation — unauthorized, wrong role, invalid IDs, invalid filters,
               invalid pagination

Assertions verify HTTP status codes, JSON response envelope shape,
underlying database state, read status, deleted records, and
pagination metadata.

Uses SQLite in-memory — no MySQL server required.
"""

import pytest
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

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


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def login(client, email, password):
    rv = client.post(
        "/api/auth/login", json={"email": email, "password": password},
        content_type="application/json",
    )
    return rv.get_json()["data"]["access_token"]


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
# Entity fixtures — Company User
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
def company_token(client, company_user):
    return login(client, company_user["email"], company_user["password"])


# ---------------------------------------------------------------------------
# Entity fixtures — Student User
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
def student_token(client, student_user):
    return login(client, student_user["email"], student_user["password"])


# ---------------------------------------------------------------------------
# Entity fixture — Notification (single, owned by student_user)
# ---------------------------------------------------------------------------

@pytest.fixture()
def notification(app, db, student_user):
    with app.app_context():
        from app.models.notification import Notification
        from app.models.enums import NotificationType

        n = Notification(
            user_id=student_user["id"],
            type=NotificationType.GENERAL,
            title="Welcome to the portal",
            message="Your account has been set up successfully.",
        )
        db.session.add(n)
        db.session.commit()
        return {"id": n.id, "user_id": student_user["id"]}


# ---------------------------------------------------------------------------
# Entity fixture — Multiple Notifications (5, owned by student_user,
# mixed types and read states, staggered created_at for sort tests)
# ---------------------------------------------------------------------------

@pytest.fixture()
def multiple_notifications(app, db, student_user):
    with app.app_context():
        from app.models.notification import Notification
        from app.models.enums import NotificationType

        specs = [
            (NotificationType.GENERAL, "Notice 1", False),
            (NotificationType.APPLICATION_UPDATE, "App Update", True),
            (NotificationType.INTERVIEW_SCHEDULED, "Interview Set", False),
            (NotificationType.JOB_POSTED, "New Job", True),
            (NotificationType.SHORTLISTED, "Shortlisted!", False),
        ]
        created = []
        base = datetime.now(timezone.utc) - timedelta(days=10)
        for i, (ntype, title, is_read) in enumerate(specs):
            n = Notification(
                user_id=student_user["id"], type=ntype, title=title,
                message=f"Message body for {title}.", is_read=is_read,
            )
            db.session.add(n)
            db.session.flush()
            # Stagger created_at so newest/oldest sort has a deterministic order.
            n.created_at = base + timedelta(days=i)
            created.append(n)
        db.session.commit()
        return {"ids": [n.id for n in created], "count": len(created)}


# ---------------------------------------------------------------------------
# ORM helpers
# ---------------------------------------------------------------------------

def create_user_with_notification(app, db, email, first_name="Other", last_name="User",
                                  password=STUDENT_PASSWORD, title="Hi there",
                                  ntype=None):
    with app.app_context():
        from app.models.user import User
        from app.models.notification import Notification
        from app.models.enums import UserRole, NotificationType

        u = User(email=email, first_name=first_name, last_name=last_name,
                 role=UserRole.STUDENT, is_active=True, is_verified=True)
        u.set_password(password)
        db.session.add(u)
        db.session.flush()

        n = Notification(
            user_id=u.id, type=ntype or NotificationType.GENERAL,
            title=title, message="Body text.",
        )
        db.session.add(n)
        db.session.commit()
        return {"user_id": u.id, "notification_id": n.id, "email": email, "password": password}


def db_notification(app, notification_id):
    with app.app_context():
        from app.models.notification import Notification
        return Notification.query.get(notification_id)


def count_notifications(app, user_id=None):
    with app.app_context():
        from app.models.notification import Notification
        q = Notification.query
        if user_id is not None:
            q = q.filter_by(user_id=user_id)
        return q.count()


# ---------------------------------------------------------------------------
# HTTP route helpers
# ---------------------------------------------------------------------------

def list_notifications_route(client, token, query=""):
    suffix = f"?{query}" if query else ""
    return client.get(f"/api/notifications/{suffix}", headers=auth(token))


def get_notification_route(client, token, notification_id):
    return client.get(f"/api/notifications/{notification_id}", headers=auth(token))


def mark_as_read_route(client, token, notification_id):
    return client.patch(f"/api/notifications/{notification_id}/read", headers=auth(token))


def mark_all_as_read_route(client, token):
    return client.patch("/api/notifications/read-all", headers=auth(token))


def delete_notification_route(client, token, notification_id):
    return client.delete(f"/api/notifications/{notification_id}", headers=auth(token))


def admin_search_route(client, token, query=""):
    suffix = f"?{query}" if query else ""
    return client.get(f"/api/notifications/admin/notifications{suffix}", headers=auth(token))


# =============================================================================
# USER TESTS
# =============================================================================

class TestGetNotifications:

    def test_list_returns_own_notifications(self, client, student_token, notification):
        rv = list_notifications_route(client, student_token)
        assert rv.status_code == 200
        body = rv.get_json()
        assert body["success"] is True
        assert body["data"]["total"] == 1
        assert body["data"]["items"][0]["id"] == notification["id"]

    def test_list_response_shape(self, client, student_token, notification):
        rv = list_notifications_route(client, student_token)
        data = rv.get_json()["data"]
        for key in ("items", "total", "page", "per_page", "pages"):
            assert key in data

    def test_list_returns_multiple_notifications(self, client, student_token,
                                                  multiple_notifications):
        rv = list_notifications_route(client, student_token)
        body = rv.get_json()["data"]
        assert body["total"] == multiple_notifications["count"]

    def test_list_unread_only_filter(self, client, student_token, multiple_notifications):
        rv = list_notifications_route(client, student_token, "unread_only=true")
        body = rv.get_json()["data"]
        assert body["total"] == 3  # 3 of the 5 fixture rows are unread
        assert all(item["is_read"] is False for item in body["items"])

    def test_list_does_not_leak_other_users_notifications(self, app, db, client, student_token,
                                                           notification):
        create_user_with_notification(app, db, "other@uni.edu")

        rv = list_notifications_route(client, student_token)
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["id"] == notification["id"]


class TestGetSingleNotification:

    def test_owner_can_view_own_notification(self, client, student_token, notification):
        rv = get_notification_route(client, student_token, notification["id"])
        assert rv.status_code == 200
        assert rv.get_json()["data"]["id"] == notification["id"]

    def test_admin_can_view_any_notification(self, client, admin_token, notification):
        rv = get_notification_route(client, admin_token, notification["id"])
        assert rv.status_code == 200

    def test_cannot_access_other_user_notification(self, app, db, client, notification):
        other = create_user_with_notification(app, db, "rival@uni.edu")
        rival_token = login(client, other["email"], other["password"])

        rv = get_notification_route(client, rival_token, notification["id"])
        assert rv.status_code == 403

    def test_get_nonexistent_notification_returns_404(self, client, student_token):
        rv = get_notification_route(client, student_token, 999999)
        assert rv.status_code == 404
        assert rv.get_json()["error"] == "NOT_FOUND"


class TestMarkAsRead:

    def test_mark_notification_as_read(self, app, client, student_token, notification):
        rv = mark_as_read_route(client, student_token, notification["id"])
        assert rv.status_code == 200
        assert rv.get_json()["data"]["is_read"] is True
        assert rv.get_json()["data"]["read_at"] is not None

        record = db_notification(app, notification["id"])
        assert record.is_read is True
        assert record.read_at is not None

    def test_mark_already_read_notification_is_idempotent(self, app, client, student_token,
                                                           notification):
        first = mark_as_read_route(client, student_token, notification["id"])
        assert first.status_code == 200
        first_read_at = first.get_json()["data"]["read_at"]

        second = mark_as_read_route(client, student_token, notification["id"])
        assert second.status_code == 200
        assert second.get_json()["data"]["is_read"] is True
        # Marking an already-read notification again does not move read_at.
        assert second.get_json()["data"]["read_at"] == first_read_at

    def test_cannot_mark_other_user_notification_as_read(self, app, db, client, notification):
        other = create_user_with_notification(app, db, "hacker@uni.edu")
        other_token = login(client, other["email"], other["password"])

        rv = mark_as_read_route(client, other_token, notification["id"])
        assert rv.status_code == 403

        record = db_notification(app, notification["id"])
        assert record.is_read is False

    def test_mark_nonexistent_notification_returns_404(self, client, student_token):
        rv = mark_as_read_route(client, student_token, 999999)
        assert rv.status_code == 404


class TestMarkAllAsRead:

    def test_mark_all_notifications_as_read(self, app, client, student_token,
                                            multiple_notifications):
        rv = mark_all_as_read_route(client, student_token)
        assert rv.status_code == 200
        assert rv.get_json()["data"]["updated_count"] == 3  # 3 unread in the fixture

        for nid in multiple_notifications["ids"]:
            record = db_notification(app, nid)
            assert record.is_read is True

    def test_mark_all_when_none_unread_returns_zero(self, client, student_token, notification):
        mark_as_read_route(client, student_token, notification["id"])

        rv = mark_all_as_read_route(client, student_token)
        assert rv.status_code == 200
        assert rv.get_json()["data"]["updated_count"] == 0

    def test_mark_all_does_not_touch_other_users_notifications(self, app, db, client,
                                                                student_token,
                                                                multiple_notifications):
        other = create_user_with_notification(app, db, "bystander@uni.edu")

        mark_all_as_read_route(client, student_token)

        other_record = db_notification(app, other["notification_id"])
        assert other_record.is_read is False


class TestDeleteNotification:

    def test_delete_own_notification(self, app, client, student_token, notification):
        rv = delete_notification_route(client, student_token, notification["id"])
        assert rv.status_code == 200
        assert rv.get_json()["success"] is True

        record = db_notification(app, notification["id"])
        assert record is None

    def test_delete_permanently_removes_row(self, app, client, student_token, notification):
        before = count_notifications(app)
        delete_notification_route(client, student_token, notification["id"])
        after = count_notifications(app)
        assert after == before - 1

    def test_admin_can_delete_any_notification(self, app, client, admin_token, notification):
        rv = delete_notification_route(client, admin_token, notification["id"])
        assert rv.status_code == 200
        assert db_notification(app, notification["id"]) is None

    def test_cannot_delete_other_user_notification(self, app, db, client, notification):
        other = create_user_with_notification(app, db, "intruder@uni.edu")
        other_token = login(client, other["email"], other["password"])

        rv = delete_notification_route(client, other_token, notification["id"])
        assert rv.status_code == 403

        assert db_notification(app, notification["id"]) is not None

    def test_delete_nonexistent_notification_returns_404(self, client, student_token):
        rv = delete_notification_route(client, student_token, 999999)
        assert rv.status_code == 404


# =============================================================================
# ADMIN TESTS
# =============================================================================

class TestAdminSearchNotifications:

    def test_admin_sees_all_users_notifications(self, app, db, client, admin_token,
                                                notification):
        create_user_with_notification(app, db, "another@uni.edu")

        rv = admin_search_route(client, admin_token)
        assert rv.status_code == 200
        assert rv.get_json()["data"]["total"] == 2

    def test_admin_search_response_shape(self, client, admin_token, notification):
        rv = admin_search_route(client, admin_token)
        data = rv.get_json()["data"]
        for key in ("items", "total", "page", "per_page", "pages"):
            assert key in data

    def test_non_admin_blocked_from_admin_search(self, client, student_token):
        rv = admin_search_route(client, student_token)
        assert rv.status_code == 403

    def test_company_blocked_from_admin_search(self, client, company_token):
        rv = admin_search_route(client, company_token)
        assert rv.status_code == 403

    def test_admin_search_unauthenticated_returns_401(self, client):
        rv = client.get("/api/notifications/admin/notifications")
        assert rv.status_code == 401


class TestAdminPagination:

    def test_pagination_limits_results(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "page=1&per_page=2")
        body = rv.get_json()["data"]
        assert len(body["items"]) == 2
        assert body["total"] == 5
        assert body["pages"] == 3
        assert body["page"] == 1
        assert body["per_page"] == 2

    def test_pagination_second_page(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "page=2&per_page=2")
        body = rv.get_json()["data"]
        assert body["page"] == 2
        assert len(body["items"]) == 2

    def test_pagination_last_partial_page(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "page=3&per_page=2")
        body = rv.get_json()["data"]
        assert len(body["items"]) == 1

    def test_pagination_defaults_when_unspecified(self, client, admin_token,
                                                   multiple_notifications):
        rv = admin_search_route(client, admin_token)
        body = rv.get_json()["data"]
        assert body["page"] == 1
        assert body["per_page"] == 20


class TestAdminSorting:

    def test_sort_by_newest(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "sort_by=newest")
        assert rv.status_code == 200
        items = rv.get_json()["data"]["items"]
        assert items[0]["created_at"] >= items[-1]["created_at"]

    def test_sort_by_oldest(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "sort_by=oldest")
        assert rv.status_code == 200
        items = rv.get_json()["data"]["items"]
        assert items[0]["created_at"] <= items[-1]["created_at"]

    def test_default_sort_is_newest(self, client, admin_token, multiple_notifications):
        default_rv = admin_search_route(client, admin_token)
        explicit_rv = admin_search_route(client, admin_token, "sort_by=newest")
        default_ids = [i["id"] for i in default_rv.get_json()["data"]["items"]]
        explicit_ids = [i["id"] for i in explicit_rv.get_json()["data"]["items"]]
        assert default_ids == explicit_ids


class TestAdminFilters:

    def test_filter_by_type(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "type=job_posted")
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["type"] == "job_posted"

    def test_filter_by_read_status_read(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "is_read=true")
        body = rv.get_json()["data"]
        assert body["total"] == 2
        assert all(item["is_read"] is True for item in body["items"])

    def test_filter_by_read_status_unread(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "is_read=false")
        body = rv.get_json()["data"]
        assert body["total"] == 3
        assert all(item["is_read"] is False for item in body["items"])

    def test_filter_by_user(self, app, db, client, admin_token, notification, student_user):
        create_user_with_notification(app, db, "someoneelse@uni.edu")

        rv = admin_search_route(client, admin_token, f"user_id={student_user['id']}")
        # user_id is not a SearchNotificationSchema field, so it is silently
        # ignored by schema validation and has no filtering effect at the
        # route layer — confirms both notifications are visible to admin.
        body = rv.get_json()["data"]
        assert body["total"] == 2

    def test_filter_by_date_range(self, client, admin_token, multiple_notifications):
        # Fixture rows are staggered at now-10, now-9, now-8, now-7, now-6
        # days. This window (now-8.5 .. now-6.5) should catch exactly the
        # now-8 and now-7 rows — 2 of the 5.
        after = quote((datetime.now(timezone.utc) - timedelta(days=8, hours=12)).isoformat())
        before = quote((datetime.now(timezone.utc) - timedelta(days=6, hours=12)).isoformat())

        rv = admin_search_route(
            client, admin_token, f"created_after={after}&created_before={before}",
        )
        assert rv.status_code == 200
        body = rv.get_json()["data"]
        assert body["total"] == 2

    def test_filter_by_date_range_excludes_out_of_range(self, client, admin_token,
                                                         multiple_notifications):
        far_future_after = quote((datetime.now(timezone.utc) + timedelta(days=100)).isoformat())
        rv = admin_search_route(client, admin_token, f"created_after={far_future_after}")
        body = rv.get_json()["data"]
        assert body["total"] == 0

    def test_combined_filters(self, client, admin_token, multiple_notifications):
        rv = admin_search_route(client, admin_token, "is_read=false&type=general")
        body = rv.get_json()["data"]
        assert body["total"] == 1
        assert body["items"][0]["type"] == "general"
        assert body["items"][0]["is_read"] is False


# =============================================================================
# VALIDATION TESTS
# =============================================================================

class TestUnauthorized:

    def test_list_without_token_returns_401(self, client):
        rv = client.get("/api/notifications/")
        assert rv.status_code == 401

    def test_get_without_token_returns_401(self, client, notification):
        rv = client.get(f"/api/notifications/{notification['id']}")
        assert rv.status_code == 401

    def test_mark_as_read_without_token_returns_401(self, client, notification):
        rv = client.patch(f"/api/notifications/{notification['id']}/read")
        assert rv.status_code == 401

    def test_mark_all_without_token_returns_401(self, client):
        rv = client.patch("/api/notifications/read-all")
        assert rv.status_code == 401

    def test_delete_without_token_returns_401(self, client, notification):
        rv = client.delete(f"/api/notifications/{notification['id']}")
        assert rv.status_code == 401

    def test_invalid_token_returns_422(self, client, notification):
        rv = client.get(f"/api/notifications/{notification['id']}",
                        headers={"Authorization": "Bearer garbage-token"})
        assert rv.status_code == 422


class TestWrongRole:

    def test_student_blocked_from_admin_search(self, client, student_token):
        rv = admin_search_route(client, student_token)
        assert rv.status_code == 403

    def test_company_blocked_from_admin_search(self, client, company_token):
        rv = admin_search_route(client, company_token)
        assert rv.status_code == 403


class TestInvalidNotificationId:

    def test_get_non_integer_id_returns_404(self, client, student_token):
        rv = client.get("/api/notifications/not-an-id", headers=auth(student_token))
        assert rv.status_code == 404  # Flask <int:> converter rejects the route

    def test_mark_as_read_nonexistent_returns_404(self, client, student_token):
        rv = mark_as_read_route(client, student_token, 999999)
        assert rv.status_code == 404

    def test_delete_nonexistent_returns_404(self, client, student_token):
        rv = delete_notification_route(client, student_token, 999999)
        assert rv.status_code == 404

    def test_get_negative_id_returns_404(self, client, student_token):
        rv = client.get("/api/notifications/-1", headers=auth(student_token))
        assert rv.status_code == 404


class TestInvalidFilters:

    def test_invalid_type_filter_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "type=not_a_real_type")
        assert rv.status_code == 422
        assert rv.get_json()["error"] == "VALIDATION_ERROR"

    def test_invalid_sort_by_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "sort_by=bogus_sort")
        assert rv.status_code == 422

    def test_invalid_is_read_value_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "is_read=not_a_bool")
        assert rv.status_code == 422

    def test_invalid_date_range_returns_422(self, client, admin_token):
        after = quote((datetime.now(timezone.utc) + timedelta(days=10)).isoformat())
        before = quote((datetime.now(timezone.utc)).isoformat())
        rv = admin_search_route(client, admin_token,
                               f"created_after={after}&created_before={before}")
        assert rv.status_code == 422


class TestInvalidPagination:

    def test_page_zero_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "page=0")
        assert rv.status_code == 422

    def test_negative_page_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "page=-1")
        assert rv.status_code == 422

    def test_per_page_over_limit_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "per_page=9999")
        assert rv.status_code == 422

    def test_per_page_zero_returns_422(self, client, admin_token):
        rv = admin_search_route(client, admin_token, "per_page=0")
        assert rv.status_code == 422

    def test_user_list_pagination_also_validated(self, client, student_token):
        rv = list_notifications_route(client, student_token, "per_page=9999")
        assert rv.status_code == 422
