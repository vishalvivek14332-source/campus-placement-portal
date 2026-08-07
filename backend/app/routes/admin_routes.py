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
