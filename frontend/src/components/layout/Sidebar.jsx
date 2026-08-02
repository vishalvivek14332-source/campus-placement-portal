import { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import { ROUTE_PATHS } from "../../utils/routePaths";

/** Minimal inline stroke icons — no icon library is an installed dependency. */
const ICON_PATHS = {
  dashboard: "M3 3h7v7H3V3zm11 0h7v7h-7V3zM3 14h7v7H3v-7zm11 0h7v7h-7v-7z",
  profile: "M12 12a4 4 0 100-8 4 4 0 000 8zm-7 8a7 7 0 0114 0",
  jobs: "M3 7h18M3 7l1.5 12A2 2 0 006.49 21h11.02a2 2 0 001.99-1.79L21 7M8 7V5a2 2 0 012-2h4a2 2 0 012 2v2",
  applications: "M9 12h6m-6 4h6M9 8h6M5 3h14a2 2 0 012 2v14a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2z",
  interviews: "M8 7V3m8 4V3M4 11h16M5 5h14a2 2 0 012 2v12a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2z",
  notifications: "M15 17h5l-1.4-1.4A2 2 0 0118 14.2V11a6 6 0 10-12 0v3.2a2 2 0 01-.6 1.4L4 17h5m6 0a3 3 0 11-6 0m6 0H9",
  logout: "M17 16l4-4m0 0l-4-4m4 4H7m6 5v1a3 3 0 01-3 3H5a3 3 0 01-3-3V6a3 3 0 013-3h5a3 3 0 013 3v1",
  collapseLeft: "M11 19l-7-7 7-7m8 14l-7-7 7-7",
  collapseRight: "M13 5l7 7-7 7M5 5l7 7-7 7",
};

function Icon({ name, className = "h-5 w-5" }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className={className} aria-hidden="true">
      <path strokeLinecap="round" strokeLinejoin="round" d={ICON_PATHS[name]} />
    </svg>
  );
}

function navItemsForRole(role) {
  const jobs = { label: "Jobs", to: ROUTE_PATHS.JOBS, icon: "jobs" };
  const applications = { label: "Applications", to: ROUTE_PATHS.APPLICATIONS, icon: "applications" };
  const interviews = { label: "Interviews", to: ROUTE_PATHS.INTERVIEWS, icon: "interviews" };
  const notifications = { label: "Notifications", to: ROUTE_PATHS.NOTIFICATIONS, icon: "notifications" };

  if (role === ROLES.ADMIN) {
    return [
      { label: "Dashboard", to: ROUTE_PATHS.ADMIN_DASHBOARD, icon: "dashboard" },
      jobs,
      applications,
      interviews,
      notifications,
    ];
  }

  if (role === ROLES.COMPANY) {
    return [
      { label: "Dashboard", to: ROUTE_PATHS.COMPANY_DASHBOARD, icon: "dashboard" },
      { label: "Profile", to: ROUTE_PATHS.COMPANY_PROFILE, icon: "profile" },
      jobs,
      applications,
      interviews,
      notifications,
    ];
  }

  // Default / student
  return [
    { label: "Dashboard", to: ROUTE_PATHS.STUDENT_DASHBOARD, icon: "dashboard" },
    { label: "Profile", to: ROUTE_PATHS.STUDENT_PROFILE, icon: "profile" },
    jobs,
    applications,
    interviews,
    notifications,
  ];
}

/**
 * Sidebar — role-specific navigation.
 *
 * Desktop: a normal-flow flex child that toggles its own width
 * (collapsed vs expanded) — DashboardLayout doesn't need to know about
 * collapse state, the content area reflows automatically since the
 * sidebar stays in document flow at lg+ widths.
 *
 * Mobile: becomes a fixed-position slide-in drawer, controlled by the
 * `isMobileOpen`/`onCloseMobile` props (state lives in DashboardLayout
 * so Navbar's hamburger button can open it too).
 *
 * @param {{ isMobileOpen?: boolean, onCloseMobile?: () => void }} props
 */
export default function Sidebar({ isMobileOpen = false, onCloseMobile }) {
  const { role, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);

  const items = navItemsForRole(role);

  const handleLogout = async () => {
    await logout();
    navigate(ROUTE_PATHS.LOGIN, { replace: true });
  };

  const linkClass = ({ isActive }) =>
    `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
      isActive ? "bg-indigo-600 text-white" : "text-gray-300 hover:bg-gray-800 hover:text-white"
    }`;

  return (
    <>
      {/* Mobile backdrop */}
      {isMobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/50 lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside
        className={`z-40 flex h-screen flex-col bg-gray-900 transition-all duration-200
          fixed inset-y-0 left-0 transform lg:static lg:translate-x-0
          ${isMobileOpen ? "translate-x-0" : "-translate-x-full"}
          ${collapsed ? "w-20" : "w-64"}`}
      >
        <div className="flex items-center justify-between px-4 py-4">
          {!collapsed && <span className="text-sm font-semibold text-white">Placement Portal</span>}
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            className="hidden rounded-md p-1.5 text-gray-400 hover:bg-gray-800 hover:text-white lg:block"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            <Icon name={collapsed ? "collapseRight" : "collapseLeft"} className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-md p-1.5 text-gray-400 hover:bg-gray-800 hover:text-white lg:hidden"
            aria-label="Close menu"
          >
            <Icon name="collapseLeft" className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-2">
          {items.map((item) => (
            <NavLink key={item.to} to={item.to} className={linkClass} onClick={onCloseMobile} title={item.label}>
              <Icon name={item.icon} />
              {!collapsed && <span>{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-gray-800 p-2">
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium text-gray-300 hover:bg-gray-800 hover:text-white"
            title="Logout"
          >
            <Icon name="logout" />
            {!collapsed && <span>Logout</span>}
          </button>
        </div>
      </aside>
    </>
  );
}
