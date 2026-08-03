import { Link } from "react-router-dom";

import Badge from "../ui/Badge";
import EmptyState from "../ui/EmptyState";
import Pagination from "../ui/Pagination";

const SORTABLE_COLUMNS = [
  { key: "newest", label: "Applied" },
  { key: "status", label: "Status" },
  { key: "company", label: "Company" },
];

const STATUS_VARIANTS = {
  applied: "secondary",
  under_review: "info",
  shortlisted: "info",
  interview_scheduled: "warning",
  selected: "success",
  rejected: "danger",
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
              <td colSpan={showCompanyColumn ? 6 : 5} className="px-4 py-6">
                <EmptyState title="No applications found." />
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
                <Badge variant={STATUS_VARIANTS[application.status] ?? "secondary"}>
                  {formatStatusLabel(application.status)}
                </Badge>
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

      <div className="border-t border-gray-200 px-4 py-3">
        <Pagination page={page} totalPages={pages} onPageChange={onPageChange} />
      </div>
    </section>
  );
}
