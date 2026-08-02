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
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Application Statistics</h2>

      {!isLoading && error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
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
