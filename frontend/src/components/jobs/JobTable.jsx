import { Link } from "react-router-dom";

const SORTABLE_COLUMNS = [
  { key: "newest", label: "Posted" },
  { key: "deadline", label: "Deadline" },
  { key: "company_name", label: "Company" },
];

/**
 * JobTable — company-facing table of job postings, with clickable
 * sortable column headers and pagination controls.
 *
 * Purely presentational/controlled: JobList owns the actual data
 * fetch, sort state, and page state; this component only renders them
 * and reports user interactions back up.
 *
 * @param {{
 *   jobs: object[],
 *   sortBy: string,
 *   onSortChange: (sortBy: string) => void,
 *   page: number,
 *   pages: number,
 *   onPageChange: (page: number) => void,
 * }} props
 */
export default function JobTable({ jobs = [], sortBy, onSortChange, page = 1, pages = 1, onPageChange }) {
  return (
    <section className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left font-medium text-gray-500">Title</th>
            {SORTABLE_COLUMNS.map((col) => (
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
            <th className="px-4 py-3 text-left font-medium text-gray-500">Status</th>
            <th className="px-4 py-3 text-right font-medium text-gray-500">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {jobs.length === 0 && (
            <tr>
              <td colSpan={6} className="px-4 py-6 text-center text-sm text-gray-400">
                No jobs found.
              </td>
            </tr>
          )}
          {jobs.map((job) => (
            <tr key={job.id}>
              <td className="px-4 py-3 font-medium text-gray-900">{job.title}</td>
              <td className="px-4 py-3 text-gray-600">
                {job.application_deadline
                  ? new Date(job.application_deadline).toLocaleDateString()
                  : "—"}
              </td>
              <td className="px-4 py-3 text-gray-600">{job.company?.name ?? "—"}</td>
              <td className="px-4 py-3">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    job.status === "open"
                      ? "bg-green-50 text-green-700"
                      : "bg-gray-100 text-gray-600"
                  }`}
                >
                  {job.status === "open" ? "Open" : "Closed"}
                </span>
              </td>
              <td className="px-4 py-3 text-right">
                <Link to={`/jobs/${job.id}`} className="text-indigo-600 hover:text-indigo-500">
                  View
                </Link>
                <span className="mx-1 text-gray-300">|</span>
                <Link to={`/jobs/${job.id}/edit`} className="text-indigo-600 hover:text-indigo-500">
                  Edit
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
