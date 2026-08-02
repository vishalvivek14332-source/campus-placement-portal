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
 * InterviewDetailsCard — read-only display of a single interview's
 * full details: student, company, job, application, date/time,
 * duration, round, mode, meeting link/venue, interviewer, status,
 * score, feedback, internal notes, result, completed time.
 *
 * NOTE: interview_service.get_interview() returns a flat dict, so
 * nested student/job/company objects (student?.roll_number,
 * job?.title, job?.company?.name) may be undefined — falls back to
 * raw IDs in that case. Adjust if the backend's actual response shape
 * differs.
 *
 * @param {{ interview: object }} props
 */
export default function InterviewDetailsCard({ interview }) {
  if (!interview) return null;

  const job = interview.job ?? {};
  const student = interview.student ?? {};
  const company = job.company ?? {};

  return (
    <article className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">
            {job.title ?? `Job #${interview.job_id}`} — Round {interview.round_number}
            {interview.round_name ? `: ${interview.round_name}` : ""}
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            {student.first_name ? `${student.first_name} ${student.last_name ?? ""}` : `Student #${interview.student_id}`}
            {" · "}
            {company.name ?? "Company"}
          </p>
        </div>
        <span
          className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium ${
            STATUS_STYLES[interview.status] ?? "bg-gray-100 text-gray-600"
          }`}
        >
          {formatLabel(interview.status)}
        </span>
      </div>

      <dl className="mt-5 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="font-medium text-gray-500">Application</dt>
          <dd className="text-gray-700">#{interview.application_id}</dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Interviewer</dt>
          <dd className="text-gray-700">{interview.interviewer_id ? `#${interview.interviewer_id}` : "—"}</dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Interview Date</dt>
          <dd className="text-gray-700">
            {interview.scheduled_at ? new Date(interview.scheduled_at).toLocaleDateString() : "—"}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Interview Time</dt>
          <dd className="text-gray-700">
            {interview.scheduled_at ? new Date(interview.scheduled_at).toLocaleTimeString() : "—"}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Duration</dt>
          <dd className="text-gray-700">
            {interview.duration_minutes ? `${interview.duration_minutes} minutes` : "—"}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Mode</dt>
          <dd className="text-gray-700">{formatLabel(interview.mode)}</dd>
        </div>
        {interview.meeting_link && (
          <div>
            <dt className="font-medium text-gray-500">Meeting Link</dt>
            <dd>
              <a
                href={interview.meeting_link}
                target="_blank"
                rel="noreferrer"
                className="text-indigo-600 hover:text-indigo-500"
              >
                {interview.meeting_link}
              </a>
            </dd>
          </div>
        )}
        {interview.venue && (
          <div>
            <dt className="font-medium text-gray-500">Venue</dt>
            <dd className="text-gray-700">{interview.venue}</dd>
          </div>
        )}
        <div>
          <dt className="font-medium text-gray-500">Completed At</dt>
          <dd className="text-gray-700">
            {interview.completed_at ? new Date(interview.completed_at).toLocaleString() : "—"}
          </dd>
        </div>
      </dl>

      <div className="mt-5 border-t border-gray-100 pt-5">
        <h2 className="text-sm font-semibold text-gray-900">Evaluation</h2>
        <dl className="mt-2 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="font-medium text-gray-500">Score</dt>
            <dd className="text-gray-700">{interview.score ?? "—"}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Result</dt>
            <dd className="text-gray-700">{interview.result ?? "—"}</dd>
          </div>
        </dl>
        {interview.feedback && (
          <div className="mt-3">
            <dt className="font-medium text-gray-500">Feedback</dt>
            <dd className="mt-1 whitespace-pre-line text-sm text-gray-600">{interview.feedback}</dd>
          </div>
        )}
        {interview.internal_notes && (
          <div className="mt-3">
            <dt className="font-medium text-gray-500">Internal Notes</dt>
            <dd className="mt-1 whitespace-pre-line text-sm text-gray-600">{interview.internal_notes}</dd>
          </div>
        )}
      </div>
    </article>
  );
}
