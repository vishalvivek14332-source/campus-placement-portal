const inputClass =
  "rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 " +
  "focus:outline-none focus:ring-1 focus:ring-indigo-500";

const STATUSES = ["scheduled", "completed", "cancelled", "no_show"];
const MODES = ["online", "in_person", "hybrid"];

const SORT_OPTIONS = [
  { value: "newest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "upcoming", label: "Upcoming" },
  { value: "completed", label: "Completed" },
];

function formatLabel(value) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * InterviewFilters — search box + status/mode/round/date-range filters
 * + sort selector, all controlled from the parent (InterviewList).
 *
 * NOTE: the backend's SearchInterviewSchema only supports student_id /
 * company_id / job_id as numeric ID filters (no name-based text
 * search fields for those) — free-text name matching goes through the
 * shared `search` field instead (it already matches student name,
 * company name, and job title server-side). So "Student" / "Company" /
 * "Job" here are ID inputs, not name inputs.
 *
 * @param {{
 *   filters: {
 *     search?: string, status?: string, mode?: string, round_number?: string,
 *     student_id?: string, company_id?: string, job_id?: string,
 *     scheduled_after?: string, scheduled_before?: string,
 *   },
 *   sortBy: string,
 *   onFilterChange: (patch: object) => void,
 *   onSortChange: (sortBy: string) => void,
 *   showStudentCompanyFilters?: boolean,
 * }} props
 */
export default function InterviewFilters({
  filters = {},
  sortBy = "newest",
  onFilterChange,
  onSortChange,
  showStudentCompanyFilters = true,
}) {
  const handleChange = (key) => (e) => onFilterChange?.({ [key]: e.target.value });

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <input
          type="text"
          placeholder="Search interviews…"
          className={`${inputClass} lg:col-span-2`}
          value={filters.search ?? ""}
          onChange={handleChange("search")}
        />

        <select className={inputClass} value={filters.status ?? ""} onChange={handleChange("status")}>
          <option value="">All Statuses</option>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {formatLabel(status)}
            </option>
          ))}
        </select>

        <select className={inputClass} value={filters.mode ?? ""} onChange={handleChange("mode")}>
          <option value="">All Modes</option>
          {MODES.map((mode) => (
            <option key={mode} value={mode}>
              {formatLabel(mode)}
            </option>
          ))}
        </select>

        <input
          type="number"
          min={1}
          placeholder="Round #"
          className={inputClass}
          value={filters.round_number ?? ""}
          onChange={handleChange("round_number")}
        />

        {showStudentCompanyFilters && (
          <>
            <input
              type="number"
              placeholder="Student ID"
              className={inputClass}
              value={filters.student_id ?? ""}
              onChange={handleChange("student_id")}
            />
            <input
              type="number"
              placeholder="Company ID"
              className={inputClass}
              value={filters.company_id ?? ""}
              onChange={handleChange("company_id")}
            />
          </>
        )}

        <input
          type="number"
          placeholder="Job ID"
          className={inputClass}
          value={filters.job_id ?? ""}
          onChange={handleChange("job_id")}
        />

        <select className={inputClass} value={sortBy} onChange={(e) => onSortChange?.(e.target.value)}>
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              Sort: {opt.label}
            </option>
          ))}
        </select>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">From</label>
          <input
            type="date"
            className={inputClass}
            value={filters.scheduled_after ?? ""}
            onChange={handleChange("scheduled_after")}
          />
        </div>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">To</label>
          <input
            type="date"
            className={inputClass}
            value={filters.scheduled_before ?? ""}
            onChange={handleChange("scheduled_before")}
          />
        </div>
      </div>
    </section>
  );
}
