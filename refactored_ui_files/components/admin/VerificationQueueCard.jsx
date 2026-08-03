import Card from "../ui/Card";
import Badge from "../ui/Badge";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";
import EmptyState from "../ui/EmptyState";

/**
 * VerificationQueueCard — companies awaiting verification.
 *
 * Purely presentational preview list — no approve/reject actions here
 * (that belongs to a dedicated verification-management page, out of
 * scope for this dashboard).
 *
 * NOTE: assumes companyService.listCompanies({ is_verified: false })
 * is a valid filter on the admin company listing endpoint; adjust the
 * param name here if the backend's actual filter differs.
 *
 * @param {{ companies?: object[], isLoading?: boolean, error?: string|null }} props
 */
export default function VerificationQueueCard({ companies = [], isLoading = false, error = null }) {
  return (
    <Card title="Verification Queue" subtitle="Companies waiting for verification.">
      {isLoading && <Skeleton variant="text" lines={2} />}

      {!isLoading && error && <Alert variant="error">{error}</Alert>}

      {!isLoading && !error && companies.length === 0 && (
        <EmptyState title="No companies awaiting verification." />
      )}

      {!isLoading && !error && companies.length > 0 && (
        <ul className="divide-y divide-gray-100">
          {companies.map((company) => (
            <li key={company.id} className="flex items-center justify-between py-2 text-sm">
              <div>
                <p className="font-medium text-gray-900">{company.name}</p>
                <p className="text-xs text-gray-500">{company.industry ?? "Industry not set"}</p>
              </div>
              <Badge variant="warning">Pending</Badge>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
