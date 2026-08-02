/**
 * NotificationStatistics — Total / Unread / Read / Today's
 * Notifications stat tiles.
 *
 * Purely presentational — the parent (NotificationList) computes the
 * counts (via separate list calls with is_read/date filters, since
 * there's no dedicated stats endpoint) and passes them down.
 *
 * @param {{
 *   total?: number, unread?: number, read?: number, today?: number,
 *   isLoading?: boolean, error?: string|null,
 * }} props
 */
export default function NotificationStatistics({ total = 0, unread = 0, read = 0, today = 0, isLoading = false, error = null }) {
  const tiles = [
    { label: "Total Notifications", value: total },
    { label: "Unread", value: unread },
    { label: "Read", value: read },
    { label: "Today", value: today },
  ];

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Notification Statistics</h2>

      {!isLoading && error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
        {tiles.map((tile) => (
          <div key={tile.label} className="rounded-md bg-gray-50 p-4">
            <p className="text-xs font-medium text-gray-500">{tile.label}</p>
            {isLoading ? (
              <span className="mt-2 block h-7 w-10 animate-pulse rounded bg-gray-200" />
            ) : (
              <p className="mt-1 text-xl font-semibold text-gray-900">{tile.value}</p>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
