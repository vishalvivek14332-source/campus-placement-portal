import Card from "../ui/Card";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";

/**
 * ApplicationStatistics — status-breakdown stat tiles.
 *
 * Purely presentational — the parent (ApplicationList) computes the
 * counts (typically via separate per-status list calls, since the
 * current applicationService has no dedicated stats endpoint) and
 * passes them down.
 *
 * @param {{
 *   total?: number, pending?: number, shortlisted?: number,
 *   interviewScheduled?: number, selected?: number, rejected?: number,
 *   isLoading?: boolean, error?: string|null,
 * }} props
 */
export default function ApplicationStatistics({
  total = 0,
  pending = 0,
  shortlisted = 0,
  interviewScheduled = 0,
  selected = 0,
  rejected = 0,
  isLoading = false,
  error = null,
}) {
  const tiles = [
    { label: "Total Applications", value: total },
    { label: "Pending", value: pending },
    { label: "Shortlisted", value: shortlisted },
    { label: "Interview Scheduled", value: interviewScheduled },
    { label: "Selected", value: selected },
    { label: "Rejected", value: rejected },
  ];

  return (
    <Card title="Application Statistics">
      {!isLoading && error && <Alert variant="error">{error}</Alert>}

      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        {tiles.map((tile) => (
          <div key={tile.label} className="rounded-md bg-gray-50 p-4">
            <p className="text-xs font-medium text-gray-500">{tile.label}</p>
            {isLoading ? (
              <Skeleton variant="text" lines={1} className="mt-2 w-10" />
            ) : (
              <p className="mt-1 text-xl font-semibold text-gray-900">{tile.value}</p>
            )}
          </div>
        ))}
      </div>
    </Card>
  );
}
