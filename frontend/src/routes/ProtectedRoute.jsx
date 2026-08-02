import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { ROUTE_PATHS } from "../utils/routePaths";

/**
 * ProtectedRoute — gates a route subtree behind authentication.
 *
 * Usage (see routes/AppRoutes.jsx):
 *   <Route element={<ProtectedRoute />}>
 *     <Route path="/student/dashboard" element={<StudentDashboardPage />} />
 *   </Route>
 */
export default function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    // TODO: replace with a proper full-page loading spinner component.
    return null;
  }

  if (!isAuthenticated) {
    return <Navigate to={ROUTE_PATHS.LOGIN} replace state={{ from: location }} />;
  }

  return <Outlet />;
}
