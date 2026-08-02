import { Link } from "react-router-dom";

const SORTABLE_COLUMNS = [
  { key: "newest", label: "Posted" },
  { key: "upcoming", label: "Scheduled At" },
  { key: "completed", label: "Completed" },
];

const STATUS_STYLES = {
  scheduled: "bg-indigo-50 text-indigo-700",
  completed: "bg-green-50 text-green-700",
  cancelled: "bg-red-50 text-red-700",
  no_show: "bg-gray-100 text-gray-600",
};

function formatLabel(value) {
  return value?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * InterviewTable — company/admin table of interviews, with clickable
 * sortable column headers and pagination controls.
 *
 * Purely presentational/controlled: InterviewList owns the actual
 * data fetch, sort state, and page state.
 *
 * @param {{
 *   interviews: object[],
 *   showStudentColumn?: boolean,
 *   sortBy: string,
 *   onSortChange: (sortBy: string) => void,
 *   page: number,
 *   pages: number,
 *   onPageChange: (page: number) => void,
 * }} props
 */
export default function InterviewTable({
  interviews = [],
  showStudentColumn = true,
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
            {showStudentColumn && <th className="px-4 py-3 text-left font-medium text-gray-500">Student</th>}
            <th className="px-4 py-3 text-left font-medium text-gray-500">Job</th>
            <th className="px-4 py-3 text-left font-medium text-gray-500">Round</th>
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
          {interviews.length === 0 && (
            <tr>
              <td colSpan={showStudentColumn ? 7 : 6} className="px-4 py-6 text-center text-sm text-gray-400">
                No interviews found.
              </td>
            </tr>
          )}
          {interviews.map((interview) => (
            <tr key={interview.id}>
              {showStudentColumn && (
                <td className="px-4 py-3 text-gray-700">
                  {interview.student?.roll_number ?? `Student #${interview.student_id}`}
                </td>
              )}
              <td className="px-4 py-3 font-medium text-gray-900">
                {interview.job?.title ?? `Job #${interview.job_id}`}
              </td>
              <td className="px-4 py-3 text-gray-600">
                {interview.round_number}
                {interview.round_name ? ` — ${interview.round_name}` : ""}
              </td>
              <td className="px-4 py-3 text-gray-600">
                {interview.created_at ? new Date(interview.created_at).toLocaleDateString() : "—"}
              </td>
              <td className="px-4 py-3 text-gray-600">
                {interview.scheduled_at ? new Date(interview.scheduled_at).toLocaleString() : "—"}
              </td>
              <td className="px-4 py-3 text-gray-600">
                {interview.completed_at ? new Date(interview.completed_at).toLocaleString() : "—"}
              </td>
              <td className="px-4 py-3">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    STATUS_STYLES[interview.status] ?? "bg-gray-100 text-gray-600"
                  }`}
                >
                  {formatLabel(interview.status)}
                </span>
              </td>
              <td className="px-4 py-3 text-right">
                <Link to={`/interviews/${interview.id}`} className="text-indigo-600 hover:text-indigo-500">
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
