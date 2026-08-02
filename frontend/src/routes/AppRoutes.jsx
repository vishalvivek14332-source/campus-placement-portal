import { Routes, Route, Navigate } from "react-router-dom";

import ProtectedRoute from "./ProtectedRoute";
import RoleBasedRoute from "./RoleBasedRoute";

import AuthLayout from "../layouts/AuthLayout";
import AdminLayout from "../layouts/AdminLayout";
import StudentLayout from "../layouts/StudentLayout";
import CompanyLayout from "../layouts/CompanyLayout";
import DashboardLayout from "../layouts/DashboardLayout";

import Login from "../pages/auth/LoginPage";
import Register from "../pages/auth/RegisterPage";

import AdminDashboard from "../pages/admin/Dashboard";
import StudentDashboard from "../pages/student/StudentDashboardPage";
import StudentProfile from "../pages/student/StudentProfilePage";
import CompanyDashboard from "../pages/company/CompanyDashboardPage";
import CompanyProfile from "../pages/company/CompanyProfilePage";

import JobList from "../pages/jobs/JobList";
import JobDetails from "../pages/jobs/JobDetails";
import CreateJob from "../pages/jobs/CreateJob";
import EditJob from "../pages/jobs/EditJob";

import ApplicationList from "../pages/applications/ApplicationList";
import ApplicationDetails from "../pages/applications/ApplicationDetails";

import InterviewList from "../pages/interviews/InterviewList";
import InterviewDetails from "../pages/interviews/InterviewDetails";
import ScheduleInterview from "../pages/interviews/ScheduleInterview";
import EditInterview from "../pages/interviews/EditInterview";

import NotificationList from "../pages/notifications/NotificationList";

import NotFoundPage from "../pages/errors/NotFoundPage";
import ForbiddenPage from "../pages/errors/ForbiddenPage";
import ServerErrorPage from "../pages/errors/ServerErrorPage";

import { ROLES } from "../utils/constants";
import { ROUTE_PATHS } from "../utils/routePaths";

/**
 * AppRoutes — the single source of truth for the route tree.
 *
 * Structure:
 *   public (AuthLayout)               -> /login, /register
 *   protected, any role (Dashboard)   -> /jobs(+create/edit), /applications,
 *                                         /interviews(+schedule/edit), /notifications
 *   protected, admin only             -> /admin/*
 *   protected, student only           -> /student/*
 *   protected, company only           -> /company/*
 *   errors                            -> /403, /404, /500
 *
 * Every placeholder page from the original scaffold has been replaced
 * with its real implementation. Route guards (ProtectedRoute,
 * RoleBasedRoute) and layouts are unchanged — only *which* component
 * renders at each path was updated.
 *
 * /jobs/create, /jobs/:jobId/edit, /interviews/schedule, and
 * /interviews/:interviewId/edit are newly added; static segments
 * ("create", "schedule") are declared before their sibling dynamic
 * :jobId/:interviewId routes for readability (React Router v6 ranks
 * static segments above dynamic ones automatically regardless of
 * declaration order, but this keeps the file's intent clear). These
 * four routes sit under the same "any authenticated role" guard as
 * their siblings — the backend itself enforces company-only access
 * for the actual create/update calls.
 */
export default function AppRoutes() {
  return (
    <Routes>
      {/* ---- Public ---- */}
      <Route element={<AuthLayout />}>
        <Route path={ROUTE_PATHS.LOGIN} element={<Login />} />
        <Route path={ROUTE_PATHS.REGISTER} element={<Register />} />
      </Route>

      {/* ---- Protected: any authenticated role ---- */}
      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path={ROUTE_PATHS.HOME} element={<Navigate to={ROUTE_PATHS.JOBS} replace />} />

          <Route path={ROUTE_PATHS.JOBS} element={<JobList />} />
          <Route path={ROUTE_PATHS.JOB_CREATE} element={<CreateJob />} />
          <Route path={ROUTE_PATHS.JOB_EDIT} element={<EditJob />} />
          <Route path={ROUTE_PATHS.JOB_DETAIL} element={<JobDetails />} />

          <Route path={ROUTE_PATHS.APPLICATIONS} element={<ApplicationList />} />
          <Route path={ROUTE_PATHS.APPLICATION_DETAIL} element={<ApplicationDetails />} />

          <Route path={ROUTE_PATHS.INTERVIEWS} element={<InterviewList />} />
          <Route path={ROUTE_PATHS.INTERVIEW_SCHEDULE} element={<ScheduleInterview />} />
          <Route path={ROUTE_PATHS.INTERVIEW_EDIT} element={<EditInterview />} />
          <Route path={ROUTE_PATHS.INTERVIEW_DETAIL} element={<InterviewDetails />} />

          <Route path={ROUTE_PATHS.NOTIFICATIONS} element={<NotificationList />} />
        </Route>

        {/* ---- Protected: admin only ---- */}
        <Route element={<RoleBasedRoute allowedRoles={[ROLES.ADMIN]} />}>
          <Route element={<AdminLayout />}>
            <Route path={ROUTE_PATHS.ADMIN_DASHBOARD} element={<AdminDashboard />} />
          </Route>
        </Route>

        {/* ---- Protected: student only ---- */}
        <Route element={<RoleBasedRoute allowedRoles={[ROLES.STUDENT]} />}>
          <Route element={<StudentLayout />}>
            <Route path={ROUTE_PATHS.STUDENT_DASHBOARD} element={<StudentDashboard />} />
            <Route path={ROUTE_PATHS.STUDENT_PROFILE} element={<StudentProfile />} />
          </Route>
        </Route>

        {/* ---- Protected: company only ---- */}
        <Route element={<RoleBasedRoute allowedRoles={[ROLES.COMPANY]} />}>
          <Route element={<CompanyLayout />}>
            <Route path={ROUTE_PATHS.COMPANY_DASHBOARD} element={<CompanyDashboard />} />
            <Route path={ROUTE_PATHS.COMPANY_PROFILE} element={<CompanyProfile />} />
          </Route>
        </Route>
      </Route>

      {/* ---- Errors ---- */}
      <Route path={ROUTE_PATHS.FORBIDDEN} element={<ForbiddenPage />} />
      <Route path={ROUTE_PATHS.SERVER_ERROR} element={<ServerErrorPage />} />
      <Route path={ROUTE_PATHS.NOT_FOUND} element={<NotFoundPage />} />
      <Route path="*" element={<Navigate to={ROUTE_PATHS.NOT_FOUND} replace />} />
    </Routes>
  );
}
