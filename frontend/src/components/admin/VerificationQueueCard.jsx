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
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Verification Queue</h2>
      <p className="mt-1 text-sm text-gray-500">Companies waiting for verification.</p>

      <div className="mt-4">
        {isLoading && (
          <div className="space-y-2">
            <div className="h-4 w-full animate-pulse rounded bg-gray-200" />
            <div className="h-4 w-4/5 animate-pulse rounded bg-gray-200" />
          </div>
        )}

        {!isLoading && error && <p className="text-sm text-red-600">{error}</p>}

        {!isLoading && !error && companies.length === 0 && (
          <p className="text-sm text-gray-400">No companies awaiting verification.</p>
        )}

        {!isLoading && !error && companies.length > 0 && (
          <ul className="divide-y divide-gray-100">
            {companies.map((company) => (
              <li key={company.id} className="flex items-center justify-between py-2 text-sm">
                <div>
                  <p className="font-medium text-gray-900">{company.name}</p>
                  <p className="text-xs text-gray-500">{company.industry ?? "Industry not set"}</p>
                </div>
                <span className="rounded-full bg-yellow-50 px-2 py-0.5 text-xs font-medium text-yellow-700">
                  Pending
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
