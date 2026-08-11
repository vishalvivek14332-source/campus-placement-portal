"""
Tests for advanced features: WebSockets, PDF Offer Letters, and Admin CSV Data Exports.
"""

import pytest
from app.models import User, Student, Company, Job, Application
from app.models.enums import UserRole, JobStatus, ApplicationStatus
from app.utils.pdf_generator import generate_offer_letter_pdf
from app.services.notification_service import create_notification


def test_pdf_offer_letter_generator_bytes():
    class DummyUser:
        first_name = "Jane"
        last_name = "Doe"

    class DummyStudent:
        roll_number = "CS2026-001"
        department = "Computer Science"
        degree = "B.Tech"

    class DummyCompany:
        name = "Acme Corp"

    class DummyJob:
        title = "Software Engineer"
        package_ctc = "12 LPA"
        location = "Bangalore"

    class DummyApp:
        id = 101
        status = "selected"

    pdf_bytes = generate_offer_letter_pdf(DummyApp(), DummyStudent(), DummyJob(), DummyCompany(), DummyUser())
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 500


def test_admin_export_endpoint(client, db):
    # Create admin user & get token
    admin_user = User(email="admin_export@example.com", role=UserRole.ADMIN, first_name="Admin", last_name="User")
    admin_user.set_password("AdminPass123!")
    db.session.add(admin_user)
    db.session.commit()

    login_res = client.post("/api/auth/login", json={"email": "admin_export@example.com", "password": "AdminPass123!"})
    token = login_res.json["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Test export placements
    res1 = client.get("/api/admin/export/placements", headers=headers)
    assert res1.status_code == 200
    assert "text/csv" in res1.content_type
    assert "Application ID" in res1.text

    # Test export applications
    res2 = client.get("/api/admin/export/applications", headers=headers)
    assert res2.status_code == 200
    assert "text/csv" in res2.content_type
    assert "Status" in res2.text

    # Test export companies
    res3 = client.get("/api/admin/export/companies", headers=headers)
    assert res3.status_code == 200
    assert "text/csv" in res3.content_type
    assert "Company Name" in res3.text


def test_offer_letter_download_route(client, db):
    # Setup candidate & job
    student_user = User(email="student_pdf@example.com", role=UserRole.STUDENT, first_name="John", last_name="Smith")
    student_user.set_password("StudentPass123!")
    db.session.add(student_user)
    db.session.commit()

    student = Student(user_id=student_user.id, roll_number="ST-999", department="ECE", degree="B.Tech", cgpa=8.8, batch_year=2026)
    db.session.add(student)

    comp_user = User(email="hr_pdf@example.com", role=UserRole.COMPANY, first_name="HR", last_name="Manager")
    comp_user.set_password("CompanyPass123!")
    db.session.add(comp_user)
    db.session.commit()

    company = Company(user_id=comp_user.id, name="Tech giant", is_verified=True, hr_name="HR Manager", hr_email="hr_pdf@example.com")
    db.session.add(company)
    db.session.commit()

    job = Job(company_id=company.id, title="Systems Engineer", description="Test job description", status=JobStatus.OPEN, min_cgpa=6.0)
    db.session.add(job)
    db.session.commit()

    application = Application(student_id=student.id, job_id=job.id, status=ApplicationStatus.SELECTED)
    db.session.add(application)
    db.session.commit()

    # Login as student and download offer letter
    login_res = client.post("/api/auth/login", json={"email": "student_pdf@example.com", "password": "StudentPass123!"})
    token = login_res.json["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get(f"/api/applications/{application.id}/offer-letter", headers=headers)
    assert res.status_code == 200
    assert res.content_type == "application/pdf"
    assert res.data.startswith(b"%PDF")


def test_create_notification_socket_emit(db):
    user = User(email="notif_socket@example.com", role=UserRole.STUDENT, first_name="Notif", last_name="User")
    user.set_password("Pass123!")
    db.session.add(user)
    db.session.commit()

    notif_dict = create_notification(
        user_id=user.id,
        title="Live WebSocket Test",
        message="Testing socket notification dispatch",
        notification_type="general",
    )
    assert notif_dict["user_id"] == user.id
    assert notif_dict["title"] == "Live WebSocket Test"
