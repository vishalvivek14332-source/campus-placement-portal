"""
Authentication routes integration tests.
"""

import pytest

from app.models import User, Student, Company, UserRole
from app.extensions import db as _db


def test_register_student(client, db):
    # Register student
    data = {
        "email": "student@example.com",
        "password": "SecurePass123",
        "first_name": "John",
        "last_name": "Doe",
        "roll_number": "CS2025001",
        "department": "CSE",
        "degree": "B.Tech",
        "batch_year": 2025,
        "cgpa": 8.5
    }
    response = client.post("/api/auth/register/student", json=data)
    assert response.status_code == 201
    res_json = response.get_json()
    assert res_json["success"] is True
    assert "access_token" in res_json["data"]
    assert "refresh_token" in res_json["data"]
    assert res_json["data"]["user"]["email"] == "student@example.com"
    assert res_json["data"]["student"]["roll_number"] == "CS2025001"


def test_register_company(client, db):
    # Register company
    data = {
        "email": "recruiter@acme.com",
        "password": "SecurePass123",
        "first_name": "Jane",
        "last_name": "Smith",
        "company_name": "Acme Corp",
        "industry": "Technology",
        "website": "https://acme.com"
    }
    response = client.post("/api/auth/register/company", json=data)
    assert response.status_code == 201
    res_json = response.get_json()
    assert res_json["success"] is True
    assert "access_token" in res_json["data"]
    assert "refresh_token" in res_json["data"]
    assert res_json["data"]["user"]["email"] == "recruiter@acme.com"
    assert res_json["data"]["company"]["name"] == "Acme Corp"


def test_login_flow(client, db):
    # First, register a student
    from app.services.auth_service import register_student
    register_student({
        "email": "student2@example.com",
        "password": "SecurePass123",
        "first_name": "John",
        "last_name": "Doe",
        "roll_number": "CS2025002",
        "department": "CSE",
        "degree": "B.Tech",
        "batch_year": 2025
    })

    # Log in
    data = {
        "email": "student2@example.com",
        "password": "SecurePass123"
    }
    response = client.post("/api/auth/login", json=data)
    assert response.status_code == 200
    res_json = response.get_json()
    assert res_json["success"] is True
    assert "access_token" in res_json["data"]


def test_get_profile_me(client, db):
    # Register student directly
    from app.services.auth_service import register_student
    auth_data = register_student({
        "email": "student3@example.com",
        "password": "SecurePass123",
        "first_name": "John",
        "last_name": "Doe",
        "roll_number": "CS2025003",
        "department": "CSE",
        "degree": "B.Tech",
        "batch_year": 2025
    })
    access_token = auth_data["access_token"]

    # Access /api/auth/me
    headers = {"Authorization": f"Bearer {access_token}"}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    res_json = response.get_json()
    assert res_json["success"] is True
    assert res_json["data"]["user"]["email"] == "student3@example.com"
    assert res_json["data"]["student"]["roll_number"] == "CS2025003"
