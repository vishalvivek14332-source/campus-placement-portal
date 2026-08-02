function formatStatusLabel(status) {
  return status?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * ApplicationTimeline — the complete ApplicationStatusHistory audit
 * trail, driven entirely by the backend's state machine (transitions
 * are never computed client-side, only displayed).
 *
 * NOTE: assumes the application object returned by
 * applicationService.getApplicationById() includes a nested history
 * array (application.status_history, falling back to
 * application.history) with { from_status, to_status, changed_at,
 * notes } entries; adjust the field name here if the backend's actual
 * response shape differs.
 *
 * @param {{ history?: object[], isLoading?: boolean, error?: string|null }} props
 */
export default function ApplicationTimeline({ history = [], isLoading = false, error = null }) {
  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Status History</h2>

      {isLoading && (
        <div className="mt-3 space-y-2">
          <div className="h-4 w-full animate-pulse rounded bg-gray-200" />
          <div className="h-4 w-3/4 animate-pulse rounded bg-gray-200" />
        </div>
      )}

      {!isLoading && error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      {!isLoading && !error && history.length === 0 && (
        <p className="mt-2 text-sm text-gray-400">No status changes recorded yet.</p>
      )}

      {!isLoading && !error && history.length > 0 && (
        <ol className="mt-4 space-y-4 border-l border-gray-200 pl-4">
          {history.map((entry, index) => (
            <li key={entry.id ?? index} className="relative">
              <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-indigo-500" />
              <p className="text-sm font-medium text-gray-900">
                {entry.from_status ? `${formatStatusLabel(entry.from_status)} → ` : ""}
                {formatStatusLabel(entry.to_status)}
              </p>
              <p className="text-xs text-gray-500">
                {entry.changed_at ? new Date(entry.changed_at).toLocaleString() : "—"}
              </p>
              {entry.notes && <p className="mt-1 text-sm text-gray-600">{entry.notes}</p>}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
