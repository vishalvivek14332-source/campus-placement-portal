"""
Admin Blueprint — /api/admin/*

Provides admin-level management and aggregated platform statistics.
"""

from flask import Blueprint
from flask_jwt_extended import jwt_required

from app.models import Student, Company, Job, Application, Interview, User
from app.models.enums import JobStatus, ApplicationStatus, InterviewStatus
from app.utils.decorators import admin_required
from app.utils.responses import success_response, server_error

admin_bp = Blueprint("admin", __name__)


@admin_bp.get("/stats")
@jwt_required()
@admin_required
def get_admin_stats_route():
    """
    Get aggregated system stats for the Admin Dashboard.
    """
    try:
        # Student stats (join User to exclude deleted users)
        total_students = (
            Student.query.join(User, Student.user_id == User.id)
            .filter(User.deleted_at.is_(None))
            .count()
        )

        # Company stats
        total_companies = Company.query.filter(Company.deleted_at.is_(None)).count()
        verified_companies = Company.query.filter(
            Company.deleted_at.is_(None), Company.is_verified.is_(True)
        ).count()
        pending_companies = Company.query.filter(
            Company.deleted_at.is_(None), Company.is_verified.is_(False)
        ).count()

        # Job stats
        total_jobs = Job.query.filter(Job.deleted_at.is_(None)).count()
        active_jobs = Job.query.filter(
            Job.deleted_at.is_(None), Job.status == JobStatus.OPEN
        ).count()

        # Application stats & breakdown
        total_applications = Application.query.count()
        applied_count = Application.query.filter_by(status=ApplicationStatus.APPLIED).count()
        under_review_count = Application.query.filter_by(status=ApplicationStatus.UNDER_REVIEW).count()
        shortlisted_count = Application.query.filter_by(status=ApplicationStatus.SHORTLISTED).count()
        interview_scheduled_count = Application.query.filter_by(status=ApplicationStatus.INTERVIEW_SCHEDULED).count()
        selected_count = Application.query.filter_by(status=ApplicationStatus.SELECTED).count()
        rejected_count = Application.query.filter_by(status=ApplicationStatus.REJECTED).count()

        # Interview stats
        total_interviews = Interview.query.count()
        scheduled_interviews = Interview.query.filter_by(status=InterviewStatus.SCHEDULED).count()
        completed_interviews = Interview.query.filter_by(status=InterviewStatus.COMPLETED).count()

        # Placement rate calculation
        placement_rate = (
            round((selected_count / total_students) * 100, 1)
            if total_students > 0
            else 0.0
        )

        stats = {
            "students": {
                "total": total_students,
            },
            "companies": {
                "total": total_companies,
                "verified": verified_companies,
                "pending": pending_companies,
            },
            "jobs": {
                "total": total_jobs,
                "active": active_jobs,
            },
            "applications": {
                "total": total_applications,
                "applied": applied_count,
                "under_review": under_review_count,
                "shortlisted": shortlisted_count,
                "interview_scheduled": interview_scheduled_count,
                "selected": selected_count,
                "rejected": rejected_count,
            },
            "interviews": {
                "total": total_interviews,
                "scheduled": scheduled_interviews,
                "completed": completed_interviews,
            },
            "placements": {
                "selected_count": selected_count,
                "placement_rate": placement_rate,
            },
        }

        return success_response(data=stats)
    except Exception as exc:
        return server_error(f"Failed to retrieve administrative statistics: {str(exc)}")


# ---------------------------------------------------------------------------
# GET /api/admin/export/<record_type>   —   Export placement data (CSV/Excel)
# ---------------------------------------------------------------------------

@admin_bp.get("/export/<string:record_type>")
@jwt_required()
@admin_required
def export_admin_data_route(record_type: str):
    """
    Export administrative records (placements, applications, companies) as downloadable CSV.
    """
    import csv
    import io
    from flask import Response
    from app.utils.responses import bad_request

    record_type = record_type.lower()
    if record_type not in ("placements", "applications", "companies"):
        return bad_request("Invalid export record type. Must be 'placements', 'applications', or 'companies'.")

    output = io.StringIO()
    # Write UTF-8 BOM so Excel opens CSV with proper encoding
    output.write("\ufeff")
    writer = csv.writer(output)

    if record_type == "placements":
        writer.writerow(["Application ID", "Student Name", "Roll Number", "Department", "CGPA", "Company", "Job Title", "Compensation (CTC)", "Applied Date"])
        selected_apps = Application.query.filter_by(status=ApplicationStatus.SELECTED).all()
        for app_obj in selected_apps:
            student = Student.query.get(app_obj.student_id)
            job = Job.query.get(app_obj.job_id)
            company = Company.query.get(job.company_id) if job else None
            student_user = User.query.get(student.user_id) if student else None

            s_name = f"{getattr(student_user, 'first_name', '')} {getattr(student_user, 'last_name', '')}".strip()
            roll = getattr(student, 'roll_number', '')
            dept = getattr(student, 'department', '')
            cgpa = getattr(student, 'cgpa', '')
            comp_name = getattr(company, 'name', '')
            j_title = getattr(job, 'title', '')
            ctc = getattr(job, 'package_ctc', None) or getattr(job, 'salary', '') or 'N/A'
            created = app_obj.created_at.strftime("%Y-%m-%d %H:%M") if app_obj.created_at else ''

            writer.writerow([app_obj.id, s_name, roll, dept, cgpa, comp_name, j_title, ctc, created])

    elif record_type == "applications":
        writer.writerow(["Application ID", "Student Name", "Roll Number", "Company", "Job Title", "Status", "Applied Date"])
        apps = Application.query.all()
        for app_obj in apps:
            student = Student.query.get(app_obj.student_id)
            job = Job.query.get(app_obj.job_id)
            company = Company.query.get(job.company_id) if job else None
            student_user = User.query.get(student.user_id) if student else None

            s_name = f"{getattr(student_user, 'first_name', '')} {getattr(student_user, 'last_name', '')}".strip()
            roll = getattr(student, 'roll_number', '')
            comp_name = getattr(company, 'name', '')
            j_title = getattr(job, 'title', '')
            status_val = app_obj.status.value if hasattr(app_obj.status, 'value') else str(app_obj.status)
            created = app_obj.created_at.strftime("%Y-%m-%d %H:%M") if app_obj.created_at else ''

            writer.writerow([app_obj.id, s_name, roll, comp_name, j_title, status_val, created])

    elif record_type == "companies":
        writer.writerow(["Company ID", "Company Name", "HR Name", "HR Email", "Website", "Verified", "Active Jobs"])
        companies = Company.query.filter(Company.deleted_at.is_(None)).all()
        for comp in companies:
            job_count = Job.query.filter_by(company_id=comp.id, deleted_at=None).count()
            writer.writerow([comp.id, comp.name, comp.hr_name, comp.hr_email, comp.website or '', comp.is_verified, job_count])

    csv_data = output.getvalue()
    filename = f"placement_cell_export_{record_type}.csv"
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "text/csv; charset=utf-8",
        },
    )
