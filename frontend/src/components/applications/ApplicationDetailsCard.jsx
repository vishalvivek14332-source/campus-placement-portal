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
 * ApplicationDetailsCard — read-only display of job, student, company,
 * status, applied date, resume, and cover letter for one application.
 *
 * NOTE: field names (job, student, job.company, applied_at,
 * cover_letter, student.resume_url) mirror the Application model as
 * best known; adjust if the backend's actual application schema field
 * names differ.
 *
 * @param {{ application: object }} props
 */
export default function ApplicationDetailsCard({ application }) {
  if (!application) return null;

  const job = application.job ?? {};
  const student = application.student ?? {};
  const company = job.company ?? {};

  return (
    <article className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">{job.title ?? `Job #${application.job_id}`}</h1>
          <p className="mt-1 text-sm text-gray-500">{company.name ?? "Company"}</p>
        </div>
        <span
          className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium ${
            STATUS_STYLES[application.status] ?? "bg-gray-100 text-gray-600"
          }`}
        >
          {formatStatusLabel(application.status)}
        </span>
      </div>

      <dl className="mt-5 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="font-medium text-gray-500">Applied On</dt>
          <dd className="text-gray-700">
            {application.applied_at
              ? new Date(application.applied_at).toLocaleString()
              : application.created_at
              ? new Date(application.created_at).toLocaleString()
              : "—"}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Location</dt>
          <dd className="text-gray-700">{job.location ?? "—"}</dd>
        </div>
      </dl>

      <div className="mt-5 border-t border-gray-100 pt-5">
        <h2 className="text-sm font-semibold text-gray-900">Student</h2>
        <dl className="mt-2 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="font-medium text-gray-500">Name</dt>
            <dd className="text-gray-700">
              {student.first_name ? `${student.first_name} ${student.last_name ?? ""}` : "—"}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Register Number</dt>
            <dd className="text-gray-700">{student.roll_number ?? "—"}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Department</dt>
            <dd className="text-gray-700">{student.department ?? "—"}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">CGPA</dt>
            <dd className="text-gray-700">{student.cgpa ?? "—"}</dd>
          </div>
        </dl>
        {student.resume_url && (
          <a
            href={student.resume_url}
            target="_blank"
            rel="noreferrer"
            className="mt-3 inline-block text-sm font-medium text-indigo-600 hover:text-indigo-500"
          >
            View Resume
          </a>
        )}
      </div>

      {application.cover_letter && (
        <div className="mt-5 border-t border-gray-100 pt-5">
          <h2 className="text-sm font-semibold text-gray-900">Cover Letter</h2>
          <p className="mt-2 whitespace-pre-line text-sm text-gray-600">{application.cover_letter}</p>
        </div>
      )}
    </article>
  );
}
