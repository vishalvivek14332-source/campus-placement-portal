import Card from "../ui/Card";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";
import EmptyState from "../ui/EmptyState";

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
    <Card title="Status History">
      {isLoading && <Skeleton variant="text" lines={2} />}

      {!isLoading && error && <Alert variant="error">{error}</Alert>}

      {!isLoading && !error && history.length === 0 && (
        <EmptyState title="No status changes recorded yet." />
      )}

      {!isLoading && !error && history.length > 0 && (
        <ol className="space-y-4 border-l border-gray-200 pl-4">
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
    </Card>
  );
}
