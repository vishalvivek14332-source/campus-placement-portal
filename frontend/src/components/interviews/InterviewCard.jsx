import { Link } from "react-router-dom";

const STATUS_STYLES = {
  scheduled: "bg-indigo-50 text-indigo-700",
  completed: "bg-green-50 text-green-700",
  cancelled: "bg-red-50 text-red-700",
  no_show: "bg-gray-100 text-gray-600",
};

function formatLabel(value) {
  return value?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * InterviewCard — student-facing interview card.
 *
 * NOTE: nested job/company info (job?.title, job?.company?.name) is
 * used when present; interview_service.get_interview() returns a flat
 * dict, so these may be undefined — falls back to raw IDs in that
 * case. Adjust if the backend's actual response shape differs.
 *
 * @param {{ interview: object }} props
 */
export default function InterviewCard({ interview }) {
  return (
    <Link
      to={`/interviews/${interview.id}`}
      className="block rounded-lg border border-gray-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-gray-900">
            {interview.job?.title ?? `Job #${interview.job_id}`}
          </h3>
          <p className="mt-0.5 text-sm text-gray-500">
            {interview.job?.company?.name ?? "Company"} · Round {interview.round_number}
            {interview.round_name ? ` — ${interview.round_name}` : ""}
          </p>
        </div>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${
            STATUS_STYLES[interview.status] ?? "bg-gray-100 text-gray-600"
          }`}
        >
          {formatLabel(interview.status)}
        </span>
      </div>

      <dl className="mt-3 grid grid-cols-2 gap-2 text-sm text-gray-600">
        <div>
          <dt className="text-xs text-gray-400">Date &amp; Time</dt>
          <dd>{interview.scheduled_at ? new Date(interview.scheduled_at).toLocaleString() : "—"}</dd>
        </div>
        <div>
          <dt className="text-xs text-gray-400">Mode</dt>
          <dd>{formatLabel(interview.mode)}</dd>
        </div>
      </dl>
    </Link>
  );
}
