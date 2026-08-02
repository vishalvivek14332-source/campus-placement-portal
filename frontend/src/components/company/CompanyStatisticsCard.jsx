/**
 * CompanyStatisticsCard — key stat tiles for the company dashboard:
 * active jobs, closed jobs, total applicants, upcoming interviews,
 * and verification status.
 *
 * Purely presentational. Pass `isLoading` to render skeleton
 * placeholders instead of numbers while the dashboard data loads.
 *
 * @param {{
 *   activeJobs?: number, closedJobs?: number, totalApplicants?: number,
 *   upcomingInterviews?: number, isVerified?: boolean, isLoading?: boolean
 * }} props
 */
export default function CompanyStatisticsCard({
  activeJobs = 0,
  closedJobs = 0,
  totalApplicants = 0,
  upcomingInterviews = 0,
  isVerified = false,
  isLoading = false,
}) {
  const tiles = [
    { label: "Active Jobs", value: activeJobs },
    { label: "Closed Jobs", value: closedJobs },
    { label: "Total Applicants", value: totalApplicants },
    { label: "Upcoming Interviews", value: upcomingInterviews },
  ];

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">Statistics</h2>
        {isLoading ? (
          <span className="h-5 w-24 animate-pulse rounded-full bg-gray-200" />
        ) : (
          <span
            className={`rounded-full px-3 py-1 text-xs font-medium ${
              isVerified ? "bg-green-50 text-green-700" : "bg-yellow-50 text-yellow-700"
            }`}
          >
            {isVerified ? "Verified" : "Pending Verification"}
          </span>
        )}
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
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
