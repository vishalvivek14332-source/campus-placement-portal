/**
 * StatisticsCard — reusable stat tile.
 *
 * Purely presentational. `icon` accepts any ReactNode (emoji, inline
 * SVG, etc.) rather than depending on an icon library, since none is
 * currently an installed dependency.
 *
 * @param {{
 *   title: string,
 *   value?: number|string,
 *   icon?: import("react").ReactNode,
 *   isLoading?: boolean,
 *   error?: string|null,
 * }} props
 */
export default function StatisticsCard({ title, value, icon, isLoading = false, error = null }) {
  return (
    <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-gray-500">{title}</p>
        {icon && (
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-indigo-50 text-lg">
            {icon}
          </span>
        )}
      </div>

      {isLoading && <div className="mt-2 h-8 w-16 animate-pulse rounded bg-gray-200" />}

      {!isLoading && error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      {!isLoading && !error && (
        <p className="mt-1 text-2xl font-semibold text-gray-900">{value ?? "—"}</p>
      )}
    </div>
  );
}
