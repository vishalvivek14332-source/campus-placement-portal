function formatLabel(value) {
  return value?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * NotificationCard — a single notification, with a read/unread
 * indicator dot, a "Mark as read" action (hidden once read), and a
 * Delete action.
 *
 * Purely presentational + action callbacks — NotificationList owns
 * the actual notificationService calls and loading/error state per
 * action.
 *
 * @param {{
 *   notification: object,
 *   onMarkAsRead?: (id: number) => void,
 *   onDelete?: (id: number) => void,
 *   isMarking?: boolean,
 *   isDeleting?: boolean,
 * }} props
 */
export default function NotificationCard({ notification, onMarkAsRead, onDelete, isMarking = false, isDeleting = false }) {
  return (
    <div
      className={`rounded-lg border p-4 shadow-sm ${
        notification.is_read ? "border-gray-200 bg-white" : "border-indigo-200 bg-indigo-50/40"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-2">
          <span
            className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
              notification.is_read ? "bg-gray-300" : "bg-indigo-500"
            }`}
            aria-label={notification.is_read ? "Read" : "Unread"}
          />
          <div>
            <p className={`text-sm ${notification.is_read ? "text-gray-700" : "font-semibold text-gray-900"}`}>
              {notification.title}
            </p>
            <p className="mt-0.5 text-sm text-gray-500">{notification.message}</p>
            <div className="mt-2 flex items-center gap-2 text-xs text-gray-400">
              <span className="rounded-full bg-gray-100 px-2 py-0.5 font-medium text-gray-600">
                {formatLabel(notification.type)}
              </span>
              <span>{notification.created_at ? new Date(notification.created_at).toLocaleString() : "—"}</span>
            </div>
          </div>
        </div>

        <div className="flex shrink-0 flex-col items-end gap-2">
          {!notification.is_read && (
            <button
              type="button"
              onClick={() => onMarkAsRead?.(notification.id)}
              disabled={isMarking}
              className="text-xs font-medium text-indigo-600 hover:text-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isMarking ? "Marking…" : "Mark as read"}
            </button>
          )}
          <button
            type="button"
            onClick={() => onDelete?.(notification.id)}
            disabled={isDeleting}
            className="text-xs font-medium text-red-600 hover:text-red-500 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isDeleting ? "Deleting…" : "Delete"}
          </button>
        </div>
      </div>
    </div>
  );
}
