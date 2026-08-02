function formatLabel(value) {
  return value?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * NotificationTable — admin's read-only view of searched notifications
 * across all users, with a clickable sortable "Created" header and
 * pagination controls.
 *
 * Purely presentational/controlled: NotificationList owns the actual
 * data fetch, sort state, and page state. No per-row actions — the
 * admin search view is read-only oversight (managing one's own
 * notifications is done from the "My Notifications" view instead).
 *
 * @param {{
 *   notifications: object[],
 *   sortBy: string,
 *   onSortChange: (sortBy: string) => void,
 *   page: number,
 *   pages: number,
 *   onPageChange: (page: number) => void,
 * }} props
 */
export default function NotificationTable({ notifications = [], sortBy, onSortChange, page = 1, pages = 1, onPageChange }) {
  return (
    <section className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left font-medium text-gray-500">User</th>
            <th className="px-4 py-3 text-left font-medium text-gray-500">Type</th>
            <th className="px-4 py-3 text-left font-medium text-gray-500">Title</th>
            <th className="px-4 py-3 text-left font-medium text-gray-500">Status</th>
            <th className="px-4 py-3 text-left font-medium text-gray-500">
              <button
                type="button"
                onClick={() => onSortChange?.(sortBy === "newest" ? "oldest" : "newest")}
                className="hover:text-gray-700"
              >
                Created {sortBy === "oldest" ? "↑" : "↓"}
              </button>
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {notifications.length === 0 && (
            <tr>
              <td colSpan={5} className="px-4 py-6 text-center text-sm text-gray-400">
                No notifications found.
              </td>
            </tr>
          )}
          {notifications.map((notification) => (
            <tr key={notification.id}>
              <td className="px-4 py-3 text-gray-700">
                {notification.user?.email ?? `User #${notification.user_id}`}
              </td>
              <td className="px-4 py-3 text-gray-600">{formatLabel(notification.type)}</td>
              <td className="px-4 py-3 font-medium text-gray-900">{notification.title}</td>
              <td className="px-4 py-3">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    notification.is_read ? "bg-gray-100 text-gray-600" : "bg-indigo-50 text-indigo-700"
                  }`}
                >
                  {notification.is_read ? "Read" : "Unread"}
                </span>
              </td>
              <td className="px-4 py-3 text-gray-600">
                {notification.created_at ? new Date(notification.created_at).toLocaleString() : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="flex items-center justify-between border-t border-gray-200 px-4 py-3 text-sm">
        <button
          type="button"
          onClick={() => onPageChange?.(Math.max(1, page - 1))}
          disabled={page <= 1}
          className="rounded-md border border-gray-300 px-3 py-1 text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Previous
        </button>
        <span className="text-gray-500">
          Page {page} of {pages}
        </span>
        <button
          type="button"
          onClick={() => onPageChange?.(Math.min(pages, page + 1))}
          disabled={page >= pages}
          className="rounded-md border border-gray-300 px-3 py-1 text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Next
        </button>
      </div>
    </section>
  );
}
