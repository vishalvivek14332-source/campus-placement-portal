const inputClass =
  "rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 " +
  "focus:outline-none focus:ring-1 focus:ring-indigo-500";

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
    <section className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <input
          type="text"
          placeholder="Search notifications…"
          className={`${inputClass} lg:col-span-2`}
          value={filters.search ?? ""}
          onChange={handleChange("search")}
        />

        <select className={inputClass} value={filters.type ?? ""} onChange={handleChange("type")}>
          <option value="">All Types</option>
          {TYPES.map((type) => (
            <option key={type} value={type}>
              {formatLabel(type)}
            </option>
          ))}
        </select>

        <select className={inputClass} value={filters.is_read ?? ""} onChange={handleChange("is_read")}>
          <option value="">All</option>
          <option value="false">Unread</option>
          <option value="true">Read</option>
        </select>

        {showUserFilter && (
          <input
            type="number"
            placeholder="User ID"
            className={inputClass}
            value={filters.user_id ?? ""}
            onChange={handleChange("user_id")}
          />
        )}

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
            value={filters.created_after ?? ""}
            onChange={handleChange("created_after")}
          />
        </div>

        <div className="flex items-center gap-2">
          <label className="whitespace-nowrap text-xs text-gray-500">To</label>
          <input
            type="date"
            className={inputClass}
            value={filters.created_before ?? ""}
            onChange={handleChange("created_before")}
          />
        </div>
      </div>
    </section>
  );
}
