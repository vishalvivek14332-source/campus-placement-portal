import { Link } from "react-router-dom";

const STATUS_STYLES = {
  applied: "bg-gray-100 text-gray-600",
  under_review: "bg-blue-50 text-blue-700",
  shortlisted: "bg-indigo-50 text-indigo-700",
  interview_scheduled: "bg-purple-50 text-purple-700",
  selected: "bg-green-50 text-green-700",
  rejected: "bg-red-50 text-red-700",
};

function formatStatusLabel(status) {
  return status?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * ApplicationCard — student-facing application card.
 *
 * NOTE: field names (job.title, job.company?.name, applied_at) mirror
 * the Application model as best known; adjust if the backend's actual
 * application schema field names differ.
 *
 * @param {{ application: object }} props
 */
export default function ApplicationCard({ application }) {
  return (
    <Link
      to={`/applications/${application.id}`}
      className="block rounded-lg border border-gray-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-gray-900">
            {application.job?.title ?? `Application #${application.id}`}
          </h3>
          <p className="mt-0.5 text-sm text-gray-500">{application.job?.company?.name ?? "Company"}</p>
        </div>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${
            STATUS_STYLES[application.status] ?? "bg-gray-100 text-gray-600"
          }`}
        >
          {formatStatusLabel(application.status)}
        </span>
      </div>

      <p className="mt-3 text-xs text-gray-400">
        Applied on{" "}
        {application.applied_at
          ? new Date(application.applied_at).toLocaleDateString()
          : application.created_at
          ? new Date(application.created_at).toLocaleDateString()
          : "—"}
      </p>
    </Link>
  );
}
