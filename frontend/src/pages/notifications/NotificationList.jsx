import { useEffect, useMemo, useState } from "react";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as notificationService from "../../services/notificationService";

import NotificationFilters from "../../components/notifications/NotificationFilters";
import NotificationCard from "../../components/notifications/NotificationCard";
import NotificationTable from "../../components/notifications/NotificationTable";
import NotificationStatistics from "../../components/notifications/NotificationStatistics";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/** Converts an HTML date input value ("YYYY-MM-DD") to a start/end-of-day ISO datetime. */
function toIsoRangeBound(dateValue, endOfDay) {
  if (!dateValue) return undefined;
  return `${dateValue}T${endOfDay ? "23:59:59" : "00:00:00"}`;
}

function startOfTodayIso() {
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  return now.toISOString();
}

/**
 * NotificationList page — own notifications, with mark-as-read /
 * mark-all-as-read / delete, plus (admin only) a toggle into an
 * "All Notifications" advanced-search view across every user.
 *
 * NOTE on sorting: the backend's SearchNotificationSchema currently
 * only accepts sort_by "newest"/"oldest" — "unread_first" was left
 * out (a known backend gap; notification_service.py itself does
 * support it, it just can't be reached through the schema/route). API
 * calls here always send sort_by "newest"/"oldest"; when the user
 * picks "Unread First", the already-fetched page of items is instead
 * re-sorted client-side (unread items first) rather than sent as an
 * API param — this only reorders the current page, not the full
 * result set across pages.
 *
 * NOTE: is_read/type/created_after/created_before param names and the
 * admin "All Notifications" user_id filter mirror
 * SearchNotificationSchema as best known from this session's own work
 * on it; the nested `notification.user` object in NotificationTable
 * may or may not be present depending on the backend's actual
 * to_dict() shape.
 */
export default function NotificationList() {
  const { role } = useAuth();
  const isAdmin = role === ROLES.ADMIN;

  const [view, setView] = useState("mine"); // "mine" | "all" (admin only)
  const [filters, setFilters] = useState({});
  const [sortBy, setSortBy] = useState("newest");
  const [page, setPage] = useState(1);
  const perPage = 10;

  const [notifications, setNotifications] = useState([]);
  const [pages, setPages] = useState(1);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const [stats, setStats] = useState({ total: 0, unread: 0, read: 0, today: 0 });
  const [statsState, setStatsState] = useState({ isLoading: true, error: null });

  const [markingId, setMarkingId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [isMarkingAll, setIsMarkingAll] = useState(false);
  const [actionError, setActionError] = useState(null);

  const isAdminAllView = isAdmin && view === "all";
  const fetchFn = isAdminAllView ? notificationService.searchNotifications : notificationService.listMyNotifications;

  // The API only accepts newest/oldest — "unread_first" is applied client-side below.
  const apiSortBy = sortBy === "unread_first" ? "newest" : sortBy;

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setError(null);

    const params = {
      page,
      per_page: perPage,
      sort_by: apiSortBy,
      ...filters,
      is_read: filters.is_read === "" || filters.is_read == null ? undefined : filters.is_read === "true",
      created_after: toIsoRangeBound(filters.created_after, false),
      created_before: toIsoRangeBound(filters.created_before, true),
    };

    fetchFn(params)
      .then(({ data }) => {
        if (cancelled) return;
        setNotifications(data?.data?.items ?? []);
        setPages(data?.data?.pages ?? 1);
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err, "Failed to load notifications."));
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, apiSortBy, filters, isAdminAllView]);

  useEffect(() => {
    let cancelled = false;
    setStatsState({ isLoading: true, error: null });

    const countFor = (extraParams) =>
      fetchFn({ page: 1, per_page: 1, ...extraParams }).then((res) => res?.data?.data?.total ?? 0);

    Promise.all([
      countFor({}),
      countFor({ is_read: false }),
      countFor({ is_read: true }),
      countFor({ created_after: startOfTodayIso() }),
    ])
      .then(([total, unread, read, today]) => {
        if (!cancelled) setStats({ total, unread, read, today });
      })
      .catch((err) => {
        if (!cancelled) {
          setStatsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load statistics.") });
        }
      })
      .finally(() => {
        if (!cancelled) setStatsState((s) => ({ ...s, isLoading: false }));
      });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAdminAllView]);

  const displayedNotifications = useMemo(() => {
    if (sortBy !== "unread_first") return notifications;
    return [...notifications].sort((a, b) => Number(a.is_read) - Number(b.is_read));
  }, [notifications, sortBy]);

  const handleFilterChange = (patch) => {
    setPage(1);
    setFilters((prev) => ({ ...prev, ...patch }));
  };

  const handleSortChange = (nextSort) => {
    setPage(1);
    setSortBy(nextSort);
  };

  const handleMarkAsRead = async (id) => {
    setMarkingId(id);
    setActionError(null);
    try {
      await notificationService.markAsRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch (err) {
      setActionError(extractErrorMessage(err, "Failed to mark notification as read."));
    } finally {
      setMarkingId(null);
    }
  };

  const handleDelete = async (id) => {
    setDeletingId(id);
    setActionError(null);
    try {
      await notificationService.deleteNotification(id);
      setNotifications((prev) => prev.filter((n) => n.id !== id));
    } catch (err) {
      setActionError(extractErrorMessage(err, "Failed to delete notification."));
    } finally {
      setDeletingId(null);
    }
  };

  const handleMarkAllAsRead = async () => {
    setIsMarkingAll(true);
    setActionError(null);
    try {
      await notificationService.markAllAsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch (err) {
      setActionError(extractErrorMessage(err, "Failed to mark all notifications as read."));
    } finally {
      setIsMarkingAll(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-gray-900">Notifications</h1>
        {!isAdminAllView && (
          <button
            type="button"
            onClick={handleMarkAllAsRead}
            disabled={isMarkingAll}
            className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isMarkingAll ? "Marking…" : "Mark All as Read"}
          </button>
        )}
      </div>

      {isAdmin && (
        <div className="flex gap-1 rounded-md border border-gray-200 p-1 w-fit">
          <button
            type="button"
            onClick={() => {
              setView("mine");
              setPage(1);
            }}
            className={`rounded px-4 py-1.5 text-sm font-medium transition-colors ${
              view === "mine" ? "bg-indigo-600 text-white" : "text-gray-600 hover:bg-gray-100"
            }`}
          >
            My Notifications
          </button>
          <button
            type="button"
            onClick={() => {
              setView("all");
              setPage(1);
            }}
            className={`rounded px-4 py-1.5 text-sm font-medium transition-colors ${
              view === "all" ? "bg-indigo-600 text-white" : "text-gray-600 hover:bg-gray-100"
            }`}
          >
            All Notifications (Admin)
          </button>
        </div>
      )}

      <NotificationStatistics
        total={stats.total}
        unread={stats.unread}
        read={stats.read}
        today={stats.today}
        isLoading={statsState.isLoading}
        error={statsState.error}
      />

      <NotificationFilters
        filters={filters}
        sortBy={sortBy}
        onFilterChange={handleFilterChange}
        onSortChange={handleSortChange}
        showUserFilter={isAdminAllView}
      />

      {actionError && (
        <p className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">{actionError}</p>
      )}

      {isLoading && <p className="text-sm text-gray-400">Loading notifications…</p>}
      {!isLoading && error && (
        <p className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">{error}</p>
      )}

      {!isLoading && !error && isAdminAllView && (
        <NotificationTable
          notifications={displayedNotifications}
          sortBy={sortBy === "unread_first" ? "newest" : sortBy}
          onSortChange={handleSortChange}
          page={page}
          pages={pages}
          onPageChange={setPage}
        />
      )}

      {!isLoading && !error && !isAdminAllView && (
        <>
          {displayedNotifications.length === 0 && (
            <p className="text-sm text-gray-400">No notifications yet.</p>
          )}
          <div className="space-y-3">
            {displayedNotifications.map((notification) => (
              <NotificationCard
                key={notification.id}
                notification={notification}
                onMarkAsRead={handleMarkAsRead}
                onDelete={handleDelete}
                isMarking={markingId === notification.id}
                isDeleting={deletingId === notification.id}
              />
            ))}
          </div>
          <div className="flex items-center justify-center gap-4 pt-2">
            <button
              type="button"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="rounded-md border border-gray-300 px-3 py-1 text-sm text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Previous
            </button>
            <span className="text-sm text-gray-500">
              Page {page} of {pages}
            </span>
            <button
              type="button"
              onClick={() => setPage((p) => Math.min(pages, p + 1))}
              disabled={page >= pages}
              className="rounded-md border border-gray-300 px-3 py-1 text-sm text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  );
}
