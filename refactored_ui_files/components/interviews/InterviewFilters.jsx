import Input from "../ui/Input";
import Select from "../ui/Select";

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
    <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2">
          <Input
            type="text"
            placeholder="Search interviews…"
            value={filters.search ?? ""}
            onChange={handleChange("search")}
          />
        </div>

        <Select value={filters.status ?? ""} onChange={handleChange("status")} placeholder="All Statuses">
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {formatLabel(status)}
            </option>
          ))}
        </Select>

        <Select value={filters.mode ?? ""} onChange={handleChange("mode")} placeholder="All Modes">
          {MODES.map((mode) => (
            <option key={mode} value={mode}>
              {formatLabel(mode)}
            </option>
          ))}
        </Select>

        <Input
          type="number"
          min={1}
          placeholder="Round #"
          value={filters.round_number ?? ""}
          onChange={handleChange("round_number")}
        />

        {showStudentCompanyFilters && (
          <>
            <Input type="number" placeholder="Student ID" value={filters.student_id ?? ""} onChange={handleChange("student_id")} />
            <Input type="number" placeholder="Company ID" value={filters.company_id ?? ""} onChange={handleChange("company_id")} />
          </>
        )}

        <Input type="number" placeholder="Job ID" value={filters.job_id ?? ""} onChange={handleChange("job_id")} />

        <Select value={sortBy} onChange={(e) => onSortChange?.(e.target.value)}>
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              Sort: {opt.label}
            </option>
          ))}
        </Select>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">From</label>
          <Input type="date" value={filters.scheduled_after ?? ""} onChange={handleChange("scheduled_after")} />
        </div>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">To</label>
          <Input type="date" value={filters.scheduled_before ?? ""} onChange={handleChange("scheduled_before")} />
        </div>
      </div>
    </div>
  );
}
