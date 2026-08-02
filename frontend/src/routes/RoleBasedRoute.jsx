import { Navigate, Outlet } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { ROUTE_PATHS } from "../utils/routePaths";

/**
 * RoleBasedRoute — restricts a route subtree to a given set of roles.
 * Must be nested inside a <ProtectedRoute /> so `role` is already
 * guaranteed to exist.
 *
 * Usage (see routes/AppRoutes.jsx):
 *   <Route element={<RoleBasedRoute allowedRoles={[ROLES.ADMIN]} />}>
 *     <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
 *   </Route>
 *
 * @param {{ allowedRoles?: string[] }} props
 */
export default function RoleBasedRoute({ allowedRoles = [] }) {
  const { role } = useAuth();

  if (!allowedRoles.includes(role)) {
    return <Navigate to={ROUTE_PATHS.FORBIDDEN} replace />;
  }

  return <Outlet />;
}
