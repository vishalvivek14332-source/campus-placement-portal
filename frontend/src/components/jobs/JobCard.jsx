import { Link } from "react-router-dom";

function formatSalary(job) {
  if (job.salary_min == null && job.salary_max == null) return null;
  if (job.salary_min != null && job.salary_max != null) {
    return `₹${job.salary_min.toLocaleString()} - ₹${job.salary_max.toLocaleString()}`;
  }
  return `₹${(job.salary_min ?? job.salary_max).toLocaleString()}`;
}

function formatDeadline(job) {
  const raw = job.application_deadline ?? job.deadline;
  return raw ? new Date(raw).toLocaleDateString() : "—";
}

/**
 * JobCard — student-facing job listing card.
 *
 * NOTE: field names (salary_min/salary_max, application_deadline,
 * job.company?.name) mirror the Job model as best known; adjust if the
 * backend's actual job schema field names differ.
 *
 * @param {{ job: object }} props
 */
export default function JobCard({ job }) {
  const salary = formatSalary(job);

  return (
    <Link
      to={`/jobs/${job.id}`}
      className="block rounded-lg border border-gray-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-gray-900">{job.title}</h3>
          <p className="mt-0.5 text-sm text-gray-500">{job.company?.name ?? "Company"}</p>
        </div>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${
            job.status === "open"
              ? "bg-green-50 text-green-700"
              : "bg-gray-100 text-gray-600"
          }`}
        >
          {job.status === "open" ? "Open" : "Closed"}
        </span>
      </div>

      <dl className="mt-3 grid grid-cols-2 gap-2 text-sm text-gray-600">
        <div>
          <dt className="text-xs text-gray-400">Location</dt>
          <dd>{job.location ?? "—"}</dd>
        </div>
        <div>
          <dt className="text-xs text-gray-400">Type</dt>
          <dd className="capitalize">{job.job_type?.replace("_", " ") ?? "—"}</dd>
        </div>
        {salary && (
          <div>
            <dt className="text-xs text-gray-400">Salary</dt>
            <dd>{salary}</dd>
          </div>
        )}
        <div>
          <dt className="text-xs text-gray-400">Deadline</dt>
          <dd>{formatDeadline(job)}</dd>
        </div>
      </dl>
    </Link>
  );
}
