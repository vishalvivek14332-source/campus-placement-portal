import pytest
from flask_jwt_extended import create_access_token
from app.models.user import User
from app.models.enums import UserRole

def test_admin_stats_requires_auth(client, db):
    response = client.get("/api/admin/stats")
    assert response.status_code == 401

def test_admin_stats_requires_admin_role(client, db):
    student_user = User(
        email="student_test@example.com",
        role=UserRole.STUDENT,
        first_name="Test",
        last_name="Student"
    )
    student_user.set_password("password123")
    db.session.add(student_user)
    db.session.commit()

    token = create_access_token(
        identity=str(student_user.id),
        additional_claims={"role": "student"}
    )
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/admin/stats", headers=headers)
    assert response.status_code == 403

def test_admin_stats_success(client, db):
    admin_user = User(
        email="admin_test@example.com",
        role=UserRole.ADMIN,
        first_name="Admin",
        last_name="User"
    )
    admin_user.set_password("password123")
    db.session.add(admin_user)
    db.session.commit()

    token = create_access_token(
        identity=str(admin_user.id),
        additional_claims={"role": "admin"}
    )
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/admin/stats", headers=headers)
    assert response.status_code == 200



    data = response.get_json()["data"]
    assert "students" in data
    assert "companies" in data
    assert "jobs" in data
    assert "applications" in data
    assert "interviews" in data
    assert "placements" in data
