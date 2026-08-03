import { Link } from "react-router-dom";

import Badge from "../ui/Badge";

const STATUS_VARIANTS = {
  applied: "secondary",
  under_review: "info",
  shortlisted: "info",
  interview_scheduled: "warning",
  selected: "success",
  rejected: "danger",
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
        <Badge variant={STATUS_VARIANTS[application.status] ?? "secondary"} className="shrink-0">
          {formatStatusLabel(application.status)}
        </Badge>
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
