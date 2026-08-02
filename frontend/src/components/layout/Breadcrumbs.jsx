import { Link, useLocation } from "react-router-dom";

function humanize(segment) {
  if (/^\d+$/.test(segment)) return "Details";
  return segment
    .replace(/[-_]/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * Breadcrumbs — automatically generated from the current React Router
 * location, no manual per-page configuration required.
 *
 * "/company/jobs/42/edit" becomes:
 *   Home / Company / Jobs / Details / Edit
 *
 * Purely-numeric segments (route params like :jobId) render as
 * "Details" rather than the raw ID.
 */
export default function Breadcrumbs() {
  const location = useLocation();
  const segments = location.pathname.split("/").filter(Boolean);

  if (segments.length === 0) return null;

  const crumbs = segments.map((segment, index) => ({
    label: humanize(segment),
    path: "/" + segments.slice(0, index + 1).join("/"),
    isLast: index === segments.length - 1,
  }));

  return (
    <nav aria-label="Breadcrumb" className="text-sm text-gray-500">
      <ol className="flex flex-wrap items-center gap-1">
        <li>
          <Link to="/" className="hover:text-gray-700">
            Home
          </Link>
        </li>
        {crumbs.map((crumb) => (
          <li key={crumb.path} className="flex items-center gap-1">
            <span className="text-gray-300">/</span>
            {crumb.isLast ? (
              <span className="font-medium text-gray-700">{crumb.label}</span>
            ) : (
              <Link to={crumb.path} className="hover:text-gray-700">
                {crumb.label}
              </Link>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
