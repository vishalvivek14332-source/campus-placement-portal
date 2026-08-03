import { Link } from "react-router-dom";

import Badge from "../ui/Badge";
import EmptyState from "../ui/EmptyState";
import Pagination from "../ui/Pagination";

const SORTABLE_COLUMNS = [
  { key: "newest", label: "Posted" },
  { key: "upcoming", label: "Scheduled At" },
  { key: "completed", label: "Completed" },
];

const STATUS_VARIANTS = {
  scheduled: "info",
  completed: "success",
  cancelled: "danger",
  no_show: "secondary",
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
              <td colSpan={showStudentColumn ? 7 : 6} className="px-4 py-6">
                <EmptyState title="No interviews found." />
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
                <Badge variant={STATUS_VARIANTS[interview.status] ?? "secondary"}>
                  {formatLabel(interview.status)}
                </Badge>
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

      <div className="border-t border-gray-200 px-4 py-3">
        <Pagination page={page} totalPages={pages} onPageChange={onPageChange} />
      </div>
    </section>
  );
}
