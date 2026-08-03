import Input from "../ui/Input";
import Select from "../ui/Select";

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
    <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2">
          <Input
            type="text"
            placeholder="Search applications…"
            value={filters.search ?? ""}
            onChange={handleChange("search")}
          />
        </div>

        <Select value={filters.status ?? ""} onChange={handleChange("status")} placeholder="All Statuses">
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {formatStatusLabel(status)}
            </option>
          ))}
        </Select>

        <Select value={sortBy} onChange={(e) => onSortChange?.(e.target.value)}>
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              Sort: {opt.label}
            </option>
          ))}
        </Select>

        <Input type="text" placeholder="Company" value={filters.company ?? ""} onChange={handleChange("company")} />

        <Input type="text" placeholder="Job title" value={filters.job ?? ""} onChange={handleChange("job")} />

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">Applied from</label>
          <Input type="date" value={filters.applied_after ?? ""} onChange={handleChange("applied_after")} />
        </div>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">Applied to</label>
          <Input type="date" value={filters.applied_before ?? ""} onChange={handleChange("applied_before")} />
        </div>
      </div>
    </div>
  );
}
