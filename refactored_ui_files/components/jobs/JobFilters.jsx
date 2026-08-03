import Input from "../ui/Input";
import Select from "../ui/Select";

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
    <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2">
          <Input
            type="text"
            placeholder="Search jobs…"
            value={filters.search ?? ""}
            onChange={handleChange("search")}
          />
        </div>

        <Select value={filters.status ?? ""} onChange={handleChange("status")} placeholder="All Statuses">
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {status === "open" ? "Open" : "Closed"}
            </option>
          ))}
        </Select>

        <Select value={filters.job_type ?? ""} onChange={handleChange("job_type")} placeholder="All Job Types">
          {JOB_TYPES.map((type) => (
            <option key={type} value={type}>
              {type.replace("_", " ")}
            </option>
          ))}
        </Select>

        <Input type="text" placeholder="Department" value={filters.department ?? ""} onChange={handleChange("department")} />

        <Input type="text" placeholder="Location" value={filters.location ?? ""} onChange={handleChange("location")} />

        <Input type="text" placeholder="Company" value={filters.company ?? ""} onChange={handleChange("company")} />

        <Select value={sortBy} onChange={(e) => onSortChange?.(e.target.value)}>
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              Sort: {opt.label}
            </option>
          ))}
        </Select>
      </div>
    </div>
  );
}
