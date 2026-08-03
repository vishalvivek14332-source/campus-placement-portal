import Card from "../ui/Card";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";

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
    <Card>
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-gray-500">{title}</p>
        {icon && (
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-indigo-50 text-lg">
            {icon}
          </span>
        )}
      </div>

      {isLoading && <Skeleton variant="text" lines={1} className="mt-2 w-16" />}

      {!isLoading && error && (
        <Alert variant="error" className="mt-2 px-2 py-1 text-xs">
          {error}
        </Alert>
      )}

      {!isLoading && !error && (
        <p className="mt-1 text-2xl font-semibold text-gray-900">{value ?? "—"}</p>
      )}
    </Card>
  );
}
