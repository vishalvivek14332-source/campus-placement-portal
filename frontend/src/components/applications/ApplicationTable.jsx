import { Link } from "react-router-dom";

const SORTABLE_COLUMNS = [
  { key: "newest", label: "Applied" },
  { key: "status", label: "Status" },
  { key: "company", label: "Company" },
];

const STATUS_STYLES = {
  applied: "bg-gray-100 text-gray-600",
  under_review: "bg-blue-50 text-blue-700",
  shortlisted: "bg-indigo-50 text-indigo-700",
  interview_scheduled: "bg-purple-50 text-purple-700",
  selected: "bg-green-50 text-green-700",
  rejected: "bg-red-50 text-red-700",
};

function formatStatusLabel(status) {
  return status?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * ApplicationTable — company/admin table of applicants, with clickable
 * sortable column headers and pagination controls.
 *
 * Purely presentational/controlled: ApplicationList owns the actual
 * data fetch, sort state, and page state.
 *
 * @param {{
 *   applications: object[],
 *   showCompanyColumn?: boolean,
 *   sortBy: string,
 *   onSortChange: (sortBy: string) => void,
 *   page: number,
 *   pages: number,
 *   onPageChange: (page: number) => void,
 * }} props
 */
export default function ApplicationTable({
  applications = [],
  showCompanyColumn = false,
  sortBy,
  onSortChange,
  page = 1,
  pages = 1,
  onPageChange,
}) {
  return (
    <section className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left font-medium text-gray-500">Student</th>
            <th className="px-4 py-3 text-left font-medium text-gray-500">Job</th>
            {showCompanyColumn && (
              <th className="px-4 py-3 text-left font-medium text-gray-500">
                <button
                  type="button"
                  onClick={() => onSortChange?.("company")}
                  className={`hover:text-gray-700 ${sortBy === "company" ? "text-indigo-600" : ""}`}
                >
                  Company {sortBy === "company" ? "↓" : ""}
                </button>
              </th>
            )}
            {SORTABLE_COLUMNS.filter((c) => c.key !== "company").map((col) => (
              <th key={col.key} className="px-4 py-3 text-left font-medium text-gray-500">
                <button
                  type="button"
                  onClick={() => onSortChange?.(col.key)}
                  className={`hover:text-gray-700 ${sortBy === col.key ? "text-indigo-600" : ""}`}
                >
                  {col.label} {sortBy === col.key ? "↓" : ""}
                </button>
              </th>
            ))}
            <th className="px-4 py-3 text-right font-medium text-gray-500">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {applications.length === 0 && (
            <tr>
              <td colSpan={showCompanyColumn ? 6 : 5} className="px-4 py-6 text-center text-sm text-gray-400">
                No applications found.
              </td>
            </tr>
          )}
          {applications.map((application) => (
            <tr key={application.id}>
              <td className="px-4 py-3 text-gray-700">
                {application.student?.roll_number ?? `Student #${application.student_id}`}
              </td>
              <td className="px-4 py-3 font-medium text-gray-900">
                {application.job?.title ?? `Job #${application.job_id}`}
              </td>
              {showCompanyColumn && (
                <td className="px-4 py-3 text-gray-600">{application.job?.company?.name ?? "—"}</td>
              )}
              <td className="px-4 py-3">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    STATUS_STYLES[application.status] ?? "bg-gray-100 text-gray-600"
                  }`}
                >
                  {formatStatusLabel(application.status)}
                </span>
              </td>
              <td className="px-4 py-3 text-right">
                <Link to={`/applications/${application.id}`} className="text-indigo-600 hover:text-indigo-500">
                  View
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="flex items-center justify-between border-t border-gray-200 px-4 py-3 text-sm">
        <button
          type="button"
          onClick={() => onPageChange?.(Math.max(1, page - 1))}
          disabled={page <= 1}
          className="rounded-md border border-gray-300 px-3 py-1 text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Previous
        </button>
        <span className="text-gray-500">
          Page {page} of {pages}
        </span>
        <button
          type="button"
          onClick={() => onPageChange?.(Math.min(pages, page + 1))}
          disabled={page >= pages}
          className="rounded-md border border-gray-300 px-3 py-1 text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Next
        </button>
      </div>
    </section>
  );
}
