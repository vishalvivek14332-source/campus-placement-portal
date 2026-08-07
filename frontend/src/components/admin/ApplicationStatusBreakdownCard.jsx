import Card from "../ui/Card";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";
import Badge from "../ui/Badge";

/**
 * ApplicationStatusBreakdownCard — visual breakdown of application statuses & placement metrics.
 *
 * @param {{
 *   stats?: {
 *     total?: number,
 *     applied?: number,
 *     shortlisted?: number,
 *     selected?: number,
 *     rejected?: number,
 *     withdrawn?: number,
 *   },
 *   placementRate?: number,
 *   isLoading?: boolean,
 *   error?: string|null,
 * }} props
 */
export default function ApplicationStatusBreakdownCard({
  stats = {},
  placementRate = 0,
  isLoading = false,
  error = null,
}) {
  const {
    total = 0,
    applied = 0,
    shortlisted = 0,
    selected = 0,
    rejected = 0,
    withdrawn = 0,
  } = stats;

  const items = [
    { label: "Applied", count: applied, color: "bg-blue-500", badge: "info" },
    { label: "Shortlisted", count: shortlisted, color: "bg-yellow-500", badge: "warning" },
    { label: "Selected", count: selected, color: "bg-green-600", badge: "success" },
    { label: "Rejected", count: rejected, color: "bg-red-500", badge: "danger" },
    { label: "Withdrawn", count: withdrawn, color: "bg-gray-400", badge: "secondary" },
  ];

  return (
    <Card title="Application Pipeline & Placement Rate" subtitle="Distribution of job applications across all recruitment stages.">
      {isLoading && <Skeleton variant="text" lines={4} />}

      {!isLoading && error && <Alert variant="error">{error}</Alert>}

      {!isLoading && !error && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between rounded-lg bg-indigo-50 p-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-indigo-700">Placement Rate</p>
              <p className="mt-1 text-3xl font-bold text-indigo-900">{placementRate}%</p>
            </div>
            <div className="text-right">
              <p className="text-xs font-medium text-indigo-600">Total Hired / Selected</p>
              <p className="text-xl font-bold text-indigo-900">{selected} Candidates</p>
            </div>
          </div>

          <div className="space-y-3">
            {items.map((item) => {
              const pct = total > 0 ? Math.round((item.count / total) * 100) : 0;
              return (
                <div key={item.label} className="space-y-1">
                  <div className="flex items-center justify-between text-xs font-medium text-gray-700">
                    <div className="flex items-center gap-2">
                      <Badge variant={item.badge}>{item.label}</Badge>
                      <span>{item.count}</span>
                    </div>
                    <span className="text-gray-500">{pct}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
                    <div
                      className={`h-full ${item.color} transition-all duration-300`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </Card>
  );
}
