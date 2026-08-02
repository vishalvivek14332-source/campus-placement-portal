import { Outlet } from "react-router-dom";

/**
 * DashboardLayout — shared authenticated shell (top nav / sidebar +
 * <Outlet />) used as the base for the role-specific layouts below.
 * TODO: nav bar, sidebar, notification bell — wire up via useAuth() /
 * notificationService once the UI is designed.
 */
export default function DashboardLayout() {
  return (
    <div>
      {/* TODO: <Navbar /> / <Sidebar /> go here (components/layout/) */}
      <main>
        <Outlet />
      </main>
    </div>
  );
}
