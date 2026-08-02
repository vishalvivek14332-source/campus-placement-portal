import { useState } from "react";
import { Outlet } from "react-router-dom";

import Sidebar from "../components/layout/Sidebar";
import Navbar from "../components/layout/Navbar";

/**
 * DashboardLayout — shared authenticated shell: Sidebar + Navbar +
 * content area, rendered via <Outlet />. Used as the base for every
 * role-specific layout (AdminLayout/StudentLayout/CompanyLayout all
 * render this directly) as well as the shared "any authenticated
 * role" route group in AppRoutes.jsx.
 *
 * Mobile-drawer state lives here (not in Sidebar) since both Navbar
 * (the hamburger button) and Sidebar (the drawer itself) need it.
 * Sidebar's collapse state (desktop-only) stays local to Sidebar —
 * it's a normal-flow flex child, so toggling its own width reflows
 * this layout's content area automatically without any prop-drilling.
 */
export default function DashboardLayout() {
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);

  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      <Sidebar isMobileOpen={isMobileSidebarOpen} onCloseMobile={() => setIsMobileSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar onOpenMobileSidebar={() => setIsMobileSidebarOpen(true)} />

        <main className="flex-1 overflow-y-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
