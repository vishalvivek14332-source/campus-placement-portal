/**
 * Centralized API endpoint paths — mirrors the backend blueprint
 * prefixes exactly (see backend/app/__init__.py):
 *
 *   /api/auth           /api/students        /api/companies
 *   /api/jobs           /api/applications    /api/interviews
 *   /api/notifications
 *
 * services/*.js import from here rather than hardcoding path strings.
 */

export const ENDPOINTS = Object.freeze({
  AUTH: {
    LOGIN: "/auth/login",
    LOGIN_ADMIN: "/auth/login/admin",
    REGISTER_STUDENT: "/auth/register/student",
    REGISTER_COMPANY: "/auth/register/company",
    REFRESH: "/auth/refresh",
    LOGOUT: "/auth/logout",
    ME: "/auth/me",
    CHANGE_PASSWORD: "/auth/change-password",
  },

  STUDENTS: {
    BASE: "/students/",
    ME: "/students/me",
    byId: (studentId) => `/students/${studentId}`,
  },

  COMPANIES: {
    BASE: "/companies/",
    ME: "/companies/me",
    DASHBOARD: "/companies/me/dashboard",
    byId: (companyId) => `/companies/${companyId}`,
    verify: (companyId) => `/companies/${companyId}/verify`,
    unverify: (companyId) => `/companies/${companyId}/unverify`,
    activate: (companyId) => `/companies/${companyId}/activate`,
    deactivate: (companyId) => `/companies/${companyId}/deactivate`,
  },

  JOBS: {
    BASE: "/jobs/",
    byId: (jobId) => `/jobs/${jobId}`,
  },

  APPLICATIONS: {
    BASE: "/applications/",
    COMPANY: "/applications/company/applications",
    STUDENT: "/applications/student/applications",
    byId: (applicationId) => `/applications/${applicationId}`,
  },

  INTERVIEWS: {
    BASE: "/interviews/",
    COMPANY: "/interviews/company/interviews",
    STUDENT: "/interviews/student/interviews",
    byId: (interviewId) => `/interviews/${interviewId}`,
    complete: (interviewId) => `/interviews/${interviewId}/complete`,
    feedback: (interviewId) => `/interviews/${interviewId}/feedback`,
  },

  NOTIFICATIONS: {
    BASE: "/notifications/",
    READ_ALL: "/notifications/read-all",
    ADMIN_SEARCH: "/notifications/admin/notifications",
    byId: (notificationId) => `/notifications/${notificationId}`,
    read: (notificationId) => `/notifications/${notificationId}/read`,
  },

  ADMIN: {
    STATS: "/admin/stats",
  },
});
