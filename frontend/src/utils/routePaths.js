/**
 * Centralized route path constants.
 *
 * Import these instead of hardcoding path strings, so a path can be
 * changed in exactly one place.
 */

export const ROUTE_PATHS = Object.freeze({
  // ---- Public / auth ----
  HOME: "/",
  LOGIN: "/login",
  REGISTER: "/register",

  // ---- Admin ----
  ADMIN_DASHBOARD: "/admin/dashboard",

  // ---- Student ----
  STUDENT_DASHBOARD: "/student/dashboard",
  STUDENT_PROFILE: "/student/profile",

  // ---- Company ----
  COMPANY_DASHBOARD: "/company/dashboard",
  COMPANY_PROFILE: "/company/profile",

  // ---- Jobs ----
  JOBS: "/jobs",
  JOB_CREATE: "/jobs/create",
  JOB_DETAIL: "/jobs/:jobId",
  JOB_EDIT: "/jobs/:jobId/edit",

  // ---- Applications ----
  APPLICATIONS: "/applications",
  APPLICATION_DETAIL: "/applications/:applicationId",

  // ---- Interviews ----
  INTERVIEWS: "/interviews",
  INTERVIEW_SCHEDULE: "/interviews/schedule",
  INTERVIEW_DETAIL: "/interviews/:interviewId",
  INTERVIEW_EDIT: "/interviews/:interviewId/edit",

  // ---- Notifications ----
  NOTIFICATIONS: "/notifications",

  // ---- Errors ----
  FORBIDDEN: "/403",
  NOT_FOUND: "/404",
  SERVER_ERROR: "/500",
});
