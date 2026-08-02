const inputClass =
  "rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 " +
  "focus:outline-none focus:ring-1 focus:ring-indigo-500";

const JOB_TYPES = ["full_time", "part_time", "internship", "contract"];
const STATUSES = ["open", "closed"];

const SORT_OPTIONS = [
  { value: "newest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "deadline", label: "Deadline" },
  { value: "company_name", label: "Company Name" },
];

/**
 * JobFilters — search box + status/department/location/job type/company
 * filters + sort selector, all controlled from the parent (JobList).
 *
 * NOTE: JOB_TYPES/STATUSES values mirror the backend's JobType/JobStatus
 * enums as best known; adjust if the actual enum values differ.
 *
 * @param {{
 *   filters: {
 *     search?: string, status?: string, department?: string,
 *     location?: string, job_type?: string, company?: string,
 *   },
 *   sortBy: string,
 *   onFilterChange: (patch: object) => void,
 *   onSortChange: (sortBy: string) => void,
 * }} props
 */
export default function JobFilters({ filters = {}, sortBy = "newest", onFilterChange, onSortChange }) {
  const handleChange = (key) => (e) => onFilterChange?.({ [key]: e.target.value });

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <input
          type="text"
          placeholder="Search jobs…"
          className={`${inputClass} lg:col-span-2`}
          value={filters.search ?? ""}
          onChange={handleChange("search")}
        />

        <select
          className={inputClass}
          value={filters.status ?? ""}
          onChange={handleChange("status")}
        >
          <option value="">All Statuses</option>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {status === "open" ? "Open" : "Closed"}
            </option>
          ))}
        </select>

        <select
          className={inputClass}
          value={filters.job_type ?? ""}
          onChange={handleChange("job_type")}
        >
          <option value="">All Job Types</option>
          {JOB_TYPES.map((type) => (
            <option key={type} value={type}>
              {type.replace("_", " ")}
            </option>
          ))}
        </select>

        <input
          type="text"
          placeholder="Department"
          className={inputClass}
          value={filters.department ?? ""}
          onChange={handleChange("department")}
        />

        <input
          type="text"
          placeholder="Location"
          className={inputClass}
          value={filters.location ?? ""}
          onChange={handleChange("location")}
        />

        <input
          type="text"
          placeholder="Company"
          className={inputClass}
          value={filters.company ?? ""}
          onChange={handleChange("company")}
        />

        <select
          className={inputClass}
          value={sortBy}
          onChange={(e) => onSortChange?.(e.target.value)}
        >
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              Sort: {opt.label}
            </option>
          ))}
        </select>
      </div>
    </section>
  );
}
