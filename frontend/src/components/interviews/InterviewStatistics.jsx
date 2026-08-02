/**
 * InterviewStatistics — Scheduled / Completed / Cancelled / Upcoming /
 * Average Score stat tiles.
 *
 * Purely presentational — the parent (InterviewList) computes the
 * counts (via separate per-status list calls, since there's no
 * dedicated stats endpoint) and the average score (computed
 * client-side from a page of completed interviews — an approximation,
 * not a true DB aggregate, since no dedicated average-score endpoint
 * exists either).
 *
 * @param {{
 *   scheduled?: number, completed?: number, cancelled?: number,
 *   upcoming?: number, averageScore?: number|null,
 *   isLoading?: boolean, error?: string|null,
 * }} props
 */
export default function InterviewStatistics({
  scheduled = 0,
  completed = 0,
  cancelled = 0,
  upcoming = 0,
  averageScore = null,
  isLoading = false,
  error = null,
}) {
  const tiles = [
    { label: "Scheduled", value: scheduled },
    { label: "Completed", value: completed },
    { label: "Cancelled", value: cancelled },
    { label: "Upcoming", value: upcoming },
    { label: "Average Score", value: averageScore != null ? averageScore.toFixed(1) : "—" },
  ];

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Interview Statistics</h2>

      {!isLoading && error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-5">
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
