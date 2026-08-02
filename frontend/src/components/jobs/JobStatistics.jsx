/**
 * JobStatistics — Active Jobs / Closed Jobs / Total Applicants tiles
 * for a company's own job postings.
 *
 * Purely presentational — JobList computes and passes the numbers.
 *
 * NOTE: "Total Applicants" has no dedicated count endpoint in the
 * current jobService; if the parent can't source it, pass
 * `totalApplicants={null}` and this renders "—" rather than a
 * fabricated number.
 *
 * @param {{
 *   activeJobs?: number, closedJobs?: number, totalApplicants?: number|null,
 *   isLoading?: boolean, error?: string|null,
 * }} props
 */
export default function JobStatistics({
  activeJobs = 0,
  closedJobs = 0,
  totalApplicants = null,
  isLoading = false,
  error = null,
}) {
  const tiles = [
    { label: "Active Jobs", value: activeJobs },
    { label: "Closed Jobs", value: closedJobs },
    { label: "Total Applicants", value: totalApplicants ?? "—" },
  ];

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Job Statistics</h2>

      {!isLoading && error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      <div className="mt-4 grid grid-cols-3 gap-4">
        {tiles.map((tile) => (
          <div key={tile.label} className="rounded-md bg-gray-50 p-4">
            <p className="text-sm font-medium text-gray-500">{tile.label}</p>
            {isLoading ? (
              <span className="mt-2 block h-7 w-12 animate-pulse rounded bg-gray-200" />
            ) : (
              <p className="mt-1 text-2xl font-semibold text-gray-900">{tile.value}</p>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
