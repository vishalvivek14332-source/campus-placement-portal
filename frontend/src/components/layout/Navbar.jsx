import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import * as notificationService from "../../services/notificationService";
import { ROUTE_PATHS } from "../../utils/routePaths";
import Breadcrumbs from "./Breadcrumbs";
import UserMenu from "./UserMenu";

function humanize(segment) {
  if (/^\d+$/.test(segment)) return "Details";
  return segment.replace(/[-_]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function pageTitleFor(pathname) {
  const segments = pathname.split("/").filter(Boolean);
  if (segments.length === 0) return "Home";
  const last = segments[segments.length - 1];
  // A trailing numeric ID isn't a useful title — prefer the segment before it.
  if (/^\d+$/.test(last) && segments.length > 1) return humanize(segments[segments.length - 2]);
  return humanize(last);
}

/**
 * Navbar — current page title + breadcrumbs, a notification unread
 * indicator (linking to /notifications), the user's avatar/dropdown,
 * and a hamburger button that opens the mobile Sidebar drawer.
 *
 * NOTE: the unread count is fetched once on mount via
 * notificationService.listMyNotifications({ is_read: false, per_page: 1 }),
 * reading the paginated response's `total` — a lightweight reuse of
 * the existing notifications module, not a re-implementation of it.
 * Fetch failures are non-fatal — the badge just stays hidden.
 *
 * @param {{ onOpenMobileSidebar?: () => void }} props
 */
export default function Navbar({ onOpenMobileSidebar }) {
  const { user } = useAuth();
  const location = useLocation();
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let cancelled = false;
    notificationService
      .listMyNotifications({ is_read: false, per_page: 1 })
      .then(({ data }) => {
        if (!cancelled) setUnreadCount(data?.data?.total ?? 0);
      })
      .catch(() => {
        /* Non-fatal — badge just stays at 0. */
      });
    return () => {
      cancelled = true;
    };
  }, [location.pathname]);

  return (
    <header className="flex items-center justify-between border-b border-gray-200 bg-white px-4 py-3 sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileSidebar}
          className="rounded-md p-1.5 text-gray-500 hover:bg-gray-100 lg:hidden"
          aria-label="Open menu"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-6 w-6">
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <div>
          <h1 className="text-lg font-semibold text-gray-900">{pageTitleFor(location.pathname)}</h1>
          <Breadcrumbs />
        </div>
      </div>

      <div className="flex items-center gap-4">
        {user && <span className="hidden text-sm text-gray-500 sm:inline">Hi, {user.first_name}</span>}

        <Link
          to={ROUTE_PATHS.NOTIFICATIONS}
          className="relative rounded-md p-1.5 text-gray-500 hover:bg-gray-100"
          aria-label={`Notifications${unreadCount > 0 ? ` (${unreadCount} unread)` : ""}`}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-6 w-6">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M15 17h5l-1.4-1.4A2 2 0 0118 14.2V11a6 6 0 10-12 0v3.2a2 2 0 01-.6 1.4L4 17h5m6 0a3 3 0 11-6 0m6 0H9"
            />
          </svg>
          {unreadCount > 0 && (
            <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-semibold text-white">
              {unreadCount > 9 ? "9+" : unreadCount}
            </span>
          )}
        </Link>

        <UserMenu />
      </div>
    </header>
  );
}
