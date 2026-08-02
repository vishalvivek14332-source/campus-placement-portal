/**
 * SystemOverviewCard — a broader, aggregated summary of platform
 * health, distinct from the individual StatisticsCard tiles: a short
 * narrative line plus a compact breakdown list.
 *
 * Purely presentational — AdminDashboard supplies the already-loaded
 * totals.
 *
 * @param {{
 *   totalStudents?: number, totalCompanies?: number, verifiedCompanies?: number,
 *   activeJobs?: number, scheduledInterviews?: number,
 *   isLoading?: boolean, error?: string|null,
 * }} props
 */
export default function SystemOverviewCard({
  totalStudents = 0,
  totalCompanies = 0,
  verifiedCompanies = 0,
  activeJobs = 0,
  scheduledInterviews = 0,
  isLoading = false,
  error = null,
}) {
  const verificationRate =
    totalCompanies > 0 ? Math.round((verifiedCompanies / totalCompanies) * 100) : 0;

  const rows = [
    { label: "Students on the platform", value: totalStudents },
    { label: "Registered companies", value: totalCompanies },
    { label: "Verified companies", value: `${verifiedCompanies} (${verificationRate}%)` },
    { label: "Currently active jobs", value: activeJobs },
    { label: "Interviews scheduled", value: scheduledInterviews },
  ];

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">System Overview</h2>

      {isLoading && (
        <div className="mt-3 space-y-2">
          <div className="h-4 w-full animate-pulse rounded bg-gray-200" />
          <div className="h-4 w-5/6 animate-pulse rounded bg-gray-200" />
          <div className="h-4 w-3/4 animate-pulse rounded bg-gray-200" />
        </div>
      )}

      {!isLoading && error && <p className="mt-3 text-sm text-red-600">{error}</p>}

      {!isLoading && !error && (
        <>
          <p className="mt-2 text-sm text-gray-600">
            The platform currently has {totalStudents} students and {totalCompanies} companies,
            {" "}{verificationRate}% of which are verified.
          </p>
          <dl className="mt-4 divide-y divide-gray-100 text-sm">
            {rows.map((row) => (
              <div key={row.label} className="flex items-center justify-between py-2">
                <dt className="text-gray-500">{row.label}</dt>
                <dd className="font-medium text-gray-900">{row.value}</dd>
              </div>
            ))}
          </dl>
        </>
      )}
    </section>
  );
}
