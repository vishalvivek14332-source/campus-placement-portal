import { Routes, Route, Navigate } from "react-router-dom";

import ProtectedRoute from "./ProtectedRoute";
import RoleBasedRoute from "./RoleBasedRoute";

import AuthLayout from "../layouts/AuthLayout";
import AdminLayout from "../layouts/AdminLayout";
import StudentLayout from "../layouts/StudentLayout";
import CompanyLayout from "../layouts/CompanyLayout";
import DashboardLayout from "../layouts/DashboardLayout";

import LoginPage from "../pages/auth/LoginPage";
import RegisterPage from "../pages/auth/RegisterPage";

import AdminDashboardPage from "../pages/admin/AdminDashboardPage";
import StudentDashboardPage from "../pages/student/StudentDashboardPage";
import StudentProfilePage from "../pages/student/StudentProfilePage";
import CompanyDashboardPage from "../pages/company/CompanyDashboardPage";
import CompanyProfilePage from "../pages/company/CompanyProfilePage";

import JobListPage from "../pages/jobs/JobListPage";
import JobDetailPage from "../pages/jobs/JobDetailPage";
import ApplicationListPage from "../pages/applications/ApplicationListPage";
import ApplicationDetailPage from "../pages/applications/ApplicationDetailPage";
import InterviewListPage from "../pages/interviews/InterviewListPage";
import InterviewDetailPage from "../pages/interviews/InterviewDetailPage";
import NotificationListPage from "../pages/notifications/NotificationListPage";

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
 *   protected, any role (Dashboard)   -> /jobs, /applications, /interviews, /notifications
 *   protected, admin only             -> /admin/*
 *   protected, student only           -> /student/*
 *   protected, company only           -> /company/*
 *   errors                            -> /403, /404, /500
 *
 * No UI is implemented here — every element is a placeholder page.
 * This file only defines *which* component renders at *which* path,
 * behind *which* guard.
 */
export default function AppRoutes() {
  return (
    <Routes>
      {/* ---- Public ---- */}
      <Route element={<AuthLayout />}>
        <Route path={ROUTE_PATHS.LOGIN} element={<LoginPage />} />
        <Route path={ROUTE_PATHS.REGISTER} element={<RegisterPage />} />
      </Route>

      {/* ---- Protected: any authenticated role ---- */}
      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path={ROUTE_PATHS.HOME} element={<Navigate to={ROUTE_PATHS.JOBS} replace />} />
          <Route path={ROUTE_PATHS.JOBS} element={<JobListPage />} />
          <Route path={ROUTE_PATHS.JOB_DETAIL} element={<JobDetailPage />} />
          <Route path={ROUTE_PATHS.APPLICATIONS} element={<ApplicationListPage />} />
          <Route path={ROUTE_PATHS.APPLICATION_DETAIL} element={<ApplicationDetailPage />} />
          <Route path={ROUTE_PATHS.INTERVIEWS} element={<InterviewListPage />} />
          <Route path={ROUTE_PATHS.INTERVIEW_DETAIL} element={<InterviewDetailPage />} />
          <Route path={ROUTE_PATHS.NOTIFICATIONS} element={<NotificationListPage />} />
        </Route>

        {/* ---- Protected: admin only ---- */}
        <Route element={<RoleBasedRoute allowedRoles={[ROLES.ADMIN]} />}>
          <Route element={<AdminLayout />}>
            <Route path={ROUTE_PATHS.ADMIN_DASHBOARD} element={<AdminDashboardPage />} />
          </Route>
        </Route>

        {/* ---- Protected: student only ---- */}
        <Route element={<RoleBasedRoute allowedRoles={[ROLES.STUDENT]} />}>
          <Route element={<StudentLayout />}>
            <Route path={ROUTE_PATHS.STUDENT_DASHBOARD} element={<StudentDashboardPage />} />
            <Route path={ROUTE_PATHS.STUDENT_PROFILE} element={<StudentProfilePage />} />
          </Route>
        </Route>

        {/* ---- Protected: company only ---- */}
        <Route element={<RoleBasedRoute allowedRoles={[ROLES.COMPANY]} />}>
          <Route element={<CompanyLayout />}>
            <Route path={ROUTE_PATHS.COMPANY_DASHBOARD} element={<CompanyDashboardPage />} />
            <Route path={ROUTE_PATHS.COMPANY_PROFILE} element={<CompanyProfilePage />} />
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
