import Card from "../ui/Card";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";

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
    <Card title="Job Statistics">
      {!isLoading && error && <Alert variant="error">{error}</Alert>}

      <div className="mt-4 grid grid-cols-3 gap-4">
        {tiles.map((tile) => (
          <div key={tile.label} className="rounded-md bg-gray-50 p-4">
            <p className="text-sm font-medium text-gray-500">{tile.label}</p>
            {isLoading ? (
              <Skeleton variant="text" lines={1} className="mt-2 w-12" />
            ) : (
              <p className="mt-1 text-2xl font-semibold text-gray-900">{tile.value}</p>
            )}
          </div>
        ))}
      </div>
    </Card>
  );
}
