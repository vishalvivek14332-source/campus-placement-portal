function formatSalary(job) {
  if (job.salary_min == null && job.salary_max == null) return "Not disclosed";
  if (job.salary_min != null && job.salary_max != null) {
    return `₹${job.salary_min.toLocaleString()} - ₹${job.salary_max.toLocaleString()}`;
  }
  return `₹${(job.salary_min ?? job.salary_max).toLocaleString()}`;
}

/**
 * JobDetailsCard — read-only display of a single job's full details.
 *
 * NOTE: field names (salary_min/salary_max, min_cgpa, max_backlogs,
 * eligible_departments, eligible_batches, eligible_degrees,
 * application_deadline, requirements) mirror the Job model as best
 * known; adjust if the backend's actual job schema field names differ.
 *
 * @param {{ job: object }} props
 */
export default function JobDetailsCard({ job }) {
  if (!job) return null;

  const eligibleDepartments = job.eligible_departments ?? job.eligible_departments_list ?? [];
  const eligibleBatches = job.eligible_batches ?? job.eligible_batches_list ?? [];
  const eligibleDegrees = job.eligible_degrees ?? job.eligible_degrees_list ?? [];

  return (
    <article className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">{job.title}</h1>
          <p className="mt-1 text-sm text-gray-500">
            {job.company?.name ?? "Company"} · {job.location ?? "—"}
          </p>
        </div>
        <span
          className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium ${
            job.status === "open" ? "bg-green-50 text-green-700" : "bg-gray-100 text-gray-600"
          }`}
        >
          {job.status === "open" ? "Open" : "Closed"}
        </span>
      </div>

      <div className="mt-5">
        <h2 className="text-sm font-semibold text-gray-900">Description</h2>
        <p className="mt-1 whitespace-pre-line text-sm text-gray-600">{job.description}</p>
      </div>

      {job.requirements && (
        <div className="mt-5">
          <h2 className="text-sm font-semibold text-gray-900">Requirements</h2>
          <p className="mt-1 whitespace-pre-line text-sm text-gray-600">{job.requirements}</p>
        </div>
      )}

      <dl className="mt-5 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="font-medium text-gray-500">Salary</dt>
          <dd className="text-gray-700">{formatSalary(job)}</dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Job Type</dt>
          <dd className="capitalize text-gray-700">{job.job_type?.replace("_", " ") ?? "—"}</dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Application Deadline</dt>
          <dd className="text-gray-700">
            {job.application_deadline
              ? new Date(job.application_deadline).toLocaleDateString()
              : "—"}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Openings</dt>
          <dd className="text-gray-700">{job.openings ?? "—"}</dd>
        </div>
      </dl>

      <div className="mt-5">
        <h2 className="text-sm font-semibold text-gray-900">Eligibility</h2>
        <dl className="mt-2 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="font-medium text-gray-500">Minimum CGPA</dt>
            <dd className="text-gray-700">{job.min_cgpa ?? "—"}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Max Backlogs</dt>
            <dd className="text-gray-700">{job.max_backlogs ?? "—"}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Departments</dt>
            <dd className="text-gray-700">
              {eligibleDepartments.length > 0 ? eligibleDepartments.join(", ") : "All"}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Batches</dt>
            <dd className="text-gray-700">
              {eligibleBatches.length > 0 ? eligibleBatches.join(", ") : "All"}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Degrees</dt>
            <dd className="text-gray-700">
              {eligibleDegrees.length > 0 ? eligibleDegrees.join(", ") : "All"}
            </dd>
          </div>
        </dl>
      </div>
    </article>
  );
}
