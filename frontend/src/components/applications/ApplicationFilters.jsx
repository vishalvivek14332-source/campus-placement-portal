const inputClass =
  "rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 " +
  "focus:outline-none focus:ring-1 focus:ring-indigo-500";

const STATUSES = ["applied", "under_review", "shortlisted", "interview_scheduled", "selected", "rejected"];

const SORT_OPTIONS = [
  { value: "newest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "status", label: "Status" },
  { value: "company", label: "Company" },
];

function formatStatusLabel(status) {
  return status.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * ApplicationFilters — search box + status/company/job filters + a
 * date-applied range + sort selector, all controlled from the parent
 * (ApplicationList).
 *
 * NOTE: STATUSES mirrors the backend's ApplicationStatus enum as best
 * known; adjust if the actual enum values differ.
 *
 * @param {{
 *   filters: {
 *     search?: string, status?: string, company?: string, job?: string,
 *     applied_after?: string, applied_before?: string,
 *   },
 *   sortBy: string,
 *   onFilterChange: (patch: object) => void,
 *   onSortChange: (sortBy: string) => void,
 * }} props
 */
export default function ApplicationFilters({ filters = {}, sortBy = "newest", onFilterChange, onSortChange }) {
  const handleChange = (key) => (e) => onFilterChange?.({ [key]: e.target.value });

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <input
          type="text"
          placeholder="Search applications…"
          className={`${inputClass} lg:col-span-2`}
          value={filters.search ?? ""}
          onChange={handleChange("search")}
        />

        <select className={inputClass} value={filters.status ?? ""} onChange={handleChange("status")}>
          <option value="">All Statuses</option>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {formatStatusLabel(status)}
            </option>
          ))}
        </select>

        <select className={inputClass} value={sortBy} onChange={(e) => onSortChange?.(e.target.value)}>
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              Sort: {opt.label}
            </option>
          ))}
        </select>

        <input
          type="text"
          placeholder="Company"
          className={inputClass}
          value={filters.company ?? ""}
          onChange={handleChange("company")}
        />

        <input
          type="text"
          placeholder="Job title"
          className={inputClass}
          value={filters.job ?? ""}
          onChange={handleChange("job")}
        />

        <div className="flex items-center gap-2">
          <label className="text-xs text-gray-500 whitespace-nowrap">Applied from</label>
          <input
            type="date"
            className={inputClass}
            value={filters.applied_after ?? ""}
            onChange={handleChange("applied_after")}
          />
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs text-gray-500 whitespace-nowrap">Applied to</label>
          <input
            type="date"
            className={inputClass}
            value={filters.applied_before ?? ""}
            onChange={handleChange("applied_before")}
          />
        </div>
      </div>
    </section>
  );
}
