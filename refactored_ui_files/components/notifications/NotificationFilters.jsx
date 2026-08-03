import Input from "../ui/Input";
import Select from "../ui/Select";

const TYPES = ["application_update", "interview_scheduled", "job_posted", "shortlisted", "offer_letter", "general"];

const SORT_OPTIONS = [
  { value: "newest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "unread_first", label: "Unread First" },
];

function formatLabel(value) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * NotificationFilters — search box + type/read-status/date-range
 * filters + sort selector, all controlled from the parent
 * (NotificationList). Admin view additionally shows a User ID filter.
 *
 * NOTE: TYPES mirrors the backend's NotificationType enum as best
 * known; adjust if the actual enum values differ. "Unread First" is
 * applied client-side by the parent (a known backend schema gap —
 * SearchNotificationSchema.sort_by currently only accepts
 * "newest"/"oldest" — see NotificationList.jsx for details), not sent
 * to the API as sort_by.
 *
 * @param {{
 *   filters: {
 *     search?: string, type?: string, is_read?: string,
 *     created_after?: string, created_before?: string, user_id?: string,
 *   },
 *   sortBy: string,
 *   onFilterChange: (patch: object) => void,
 *   onSortChange: (sortBy: string) => void,
 *   showUserFilter?: boolean,
 * }} props
 */
export default function NotificationFilters({
  filters = {},
  sortBy = "newest",
  onFilterChange,
  onSortChange,
  showUserFilter = false,
}) {
  const handleChange = (key) => (e) => onFilterChange?.({ [key]: e.target.value });

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2">
          <Input
            type="text"
            placeholder="Search notifications…"
            value={filters.search ?? ""}
            onChange={handleChange("search")}
          />
        </div>

        <Select value={filters.type ?? ""} onChange={handleChange("type")} placeholder="All Types">
          {TYPES.map((type) => (
            <option key={type} value={type}>
              {formatLabel(type)}
            </option>
          ))}
        </Select>

        <Select value={filters.is_read ?? ""} onChange={handleChange("is_read")} placeholder="All">
          <option value="false">Unread</option>
          <option value="true">Read</option>
        </Select>

        {showUserFilter && (
          <Input type="number" placeholder="User ID" value={filters.user_id ?? ""} onChange={handleChange("user_id")} />
        )}

        <Select value={sortBy} onChange={(e) => onSortChange?.(e.target.value)}>
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              Sort: {opt.label}
            </option>
          ))}
        </Select>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">From</label>
          <Input type="date" value={filters.created_after ?? ""} onChange={handleChange("created_after")} />
        </div>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">To</label>
          <Input type="date" value={filters.created_before ?? ""} onChange={handleChange("created_before")} />
        </div>
      </div>
    </div>
  );
}
