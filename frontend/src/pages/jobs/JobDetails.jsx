import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as jobService from "../../services/jobService";
import * as applicationService from "../../services/applicationService";
import * as companyService from "../../services/companyService";

import JobDetailsCard from "../../components/jobs/JobDetailsCard";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * JobDetails page — full job view.
 *
 * Student: shows an Apply button, or the existing application's status
 * if one is already on file for this job (checked via
 * applicationService.listMyApplications({ job_id })).
 *
 * Company: if this job belongs to the logged-in company (checked via
 * companyService.getMyProfile()), shows Edit / Close / Reopen actions.
 * Close/Reopen reuse jobService.updateJob() with a status patch — no
 * dedicated close/reopen service function exists.
 *
 * NOTE: ownership/application-lookup logic here is a best-effort
 * client-side check given the current service layer; adjust if the
 * backend exposes a more direct way to determine either.
 */
export default function JobDetails() {
  const { jobId } = useParams();
  const navigate = useNavigate();
  const { role } = useAuth();

  const [job, setJob] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const [application, setApplication] = useState(null);
  const [isApplying, setIsApplying] = useState(false);
  const [applyError, setApplyError] = useState(null);

  const [ownsJob, setOwnsJob] = useState(false);
  const [isUpdatingStatus, setIsUpdatingStatus] = useState(false);
  const [statusError, setStatusError] = useState(null);

  const loadJob = () => {
    setIsLoading(true);
    setError(null);
    return jobService
      .getJobById(jobId)
      .then(({ data }) => setJob(data?.data ?? null))
      .catch((err) => setError(extractErrorMessage(err, "Failed to load this job.")))
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    let cancelled = false;
    loadJob().then(() => {
      if (cancelled) return;
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobId]);

  useEffect(() => {
    if (role !== ROLES.STUDENT) return;
    let cancelled = false;

    applicationService
      .listMyApplications({ job_id: jobId, per_page: 1 })
      .then(({ data }) => {
        if (!cancelled) setApplication(data?.data?.items?.[0] ?? null);
      })
      .catch(() => {
        /* Non-fatal — Apply button just shows as available. */
      });

    return () => {
      cancelled = true;
    };
  }, [role, jobId]);

  useEffect(() => {
    if (role !== ROLES.COMPANY || !job) return;
    let cancelled = false;

    companyService
      .getMyProfile()
      .then(({ data }) => {
        if (!cancelled) setOwnsJob(data?.data?.id === job.company_id);
      })
      .catch(() => {
        /* Non-fatal — company actions just stay hidden. */
      });

    return () => {
      cancelled = true;
    };
  }, [role, job]);

  const handleApply = async () => {
    setIsApplying(true);
    setApplyError(null);
    try {
      const { data } = await applicationService.applyToJob({ job_id: jobId });
      setApplication(data?.data ?? null);
    } catch (err) {
      setApplyError(extractErrorMessage(err, "Failed to submit application."));
    } finally {
      setIsApplying(false);
    }
  };

  const handleStatusChange = async (nextStatus) => {
    setIsUpdatingStatus(true);
    setStatusError(null);
    try {
      await jobService.updateJob(jobId, { status: nextStatus });
      await loadJob();
    } catch (err) {
      setStatusError(extractErrorMessage(err, "Failed to update job status."));
    } finally {
      setIsUpdatingStatus(false);
    }
  };

  if (isLoading) {
    return <p className="mx-auto max-w-3xl px-4 py-8 text-sm text-gray-400">Loading job…</p>;
  }

  if (error) {
    return (
      <p className="mx-auto max-w-3xl rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
        {error}
      </p>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8">
      <JobDetailsCard job={job} />

      {role === ROLES.STUDENT && (
        <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          {applyError && <p className="mb-3 text-sm text-red-600">{applyError}</p>}
          {application ? (
            <div>
              <p className="text-sm font-medium text-gray-700">Your application status</p>
              <span className="mt-1 inline-block rounded-full bg-indigo-50 px-3 py-1 text-sm font-medium text-indigo-700">
                {application.status}
              </span>
            </div>
          ) : (
            <button
              type="button"
              onClick={handleApply}
              disabled={isApplying || job?.status !== "open"}
              className="rounded-md bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm
                         hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500
                         focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isApplying ? "Applying…" : "Apply"}
            </button>
          )}
        </section>
      )}

      {role === ROLES.COMPANY && ownsJob && (
        <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          {statusError && <p className="mb-3 text-sm text-red-600">{statusError}</p>}
          <div className="flex gap-3">
            <Link
              to={`/jobs/${jobId}/edit`}
              className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Edit
            </Link>
            {job?.status === "open" ? (
              <button
                type="button"
                onClick={() => handleStatusChange("closed")}
                disabled={isUpdatingStatus}
                className="rounded-md bg-red-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isUpdatingStatus ? "Updating…" : "Close Job"}
              </button>
            ) : (
              <button
                type="button"
                onClick={() => handleStatusChange("open")}
                disabled={isUpdatingStatus}
                className="rounded-md bg-green-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-green-500 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isUpdatingStatus ? "Updating…" : "Reopen Job"}
              </button>
            )}
          </div>
        </section>
      )}

      <button
        type="button"
        onClick={() => navigate(-1)}
        className="text-sm text-indigo-600 hover:text-indigo-500"
      >
        ← Back
      </button>
    </div>
  );
}
