/**
 * CompanyInfoCard — read-only summary of the company's profile.
 *
 * Used on CompanyDashboard for the "Company profile summary" section.
 * Purely presentational — receives the already-loaded company object
 * and renders it; loading/error states are the parent's concern.
 *
 * NOTE: field names (name, description, website, industry,
 * company_size, headquarters, contact_email, contact_phone,
 * is_verified) mirror the Company model as best known; adjust if the
 * backend's actual company schema field names differ.
 *
 * @param {{ company: object }} props
 */
export default function CompanyInfoCard({ company }) {
  if (!company) return null;

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">{company.name ?? "—"}</h2>
          <p className="mt-1 text-sm text-gray-500">{company.industry ?? "Industry not set"}</p>
        </div>
        <span
          className={`rounded-full px-3 py-1 text-xs font-medium ${
            company.is_verified
              ? "bg-green-50 text-green-700"
              : "bg-yellow-50 text-yellow-700"
          }`}
        >
          {company.is_verified ? "Verified" : "Pending Verification"}
        </span>
      </div>

      {company.description && (
        <p className="mt-4 text-sm text-gray-600">{company.description}</p>
      )}

      <dl className="mt-4 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="font-medium text-gray-500">Website</dt>
          <dd className="text-gray-700">
            {company.website ? (
              <a
                href={company.website}
                target="_blank"
                rel="noreferrer"
                className="text-indigo-600 hover:text-indigo-500"
              >
                {company.website}
              </a>
            ) : (
              "—"
            )}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Company Size</dt>
          <dd className="text-gray-700">{company.company_size ?? "—"}</dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Headquarters</dt>
          <dd className="text-gray-700">{company.headquarters ?? "—"}</dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Contact</dt>
          <dd className="text-gray-700">
            {company.contact_email ?? "—"}
            {company.contact_phone ? ` · ${company.contact_phone}` : ""}
          </dd>
        </div>
      </dl>
    </section>
  );
}
