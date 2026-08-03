import Card from "../ui/Card";
import Badge from "../ui/Badge";
import Skeleton from "../ui/Skeleton";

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
    <Card
      title="Statistics"
      actions={
        isLoading ? (
          <Skeleton variant="text" lines={1} className="w-24" />
        ) : (
          <Badge variant={isVerified ? "success" : "warning"}>
            {isVerified ? "Verified" : "Pending Verification"}
          </Badge>
        )
      }
    >
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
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
