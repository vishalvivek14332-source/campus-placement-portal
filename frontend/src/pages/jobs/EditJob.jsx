import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import * as jobService from "../../services/jobService";
import JobForm from "../../components/jobs/JobForm";
import Spinner from "../../components/ui/Spinner";
import Alert from "../../components/ui/Alert";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * EditJob page — edit an existing job posting.
 *
 * NOTE: this route ("/jobs/:jobId/edit") is not yet registered in
 * AppRoutes.jsx / ROUTE_PATHS — routing was explicitly out of scope
 * for this task. Links to it (from JobTable / JobDetails) will need
 * routing wired up separately for this page to be reachable.
 */
export default function EditJob() {
  const { jobId } = useParams();
  const navigate = useNavigate();

  const [job, setJob] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [serverError, setServerError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setLoadError(null);

    jobService
      .getJobById(jobId)
      .then(({ data }) => {
        if (!cancelled) setJob(data?.data ?? null);
      })
      .catch((err) => {
        if (!cancelled) setLoadError(extractErrorMessage(err, "Failed to load this job."));
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [jobId]);

  const handleSubmit = async (payload) => {
    setIsSubmitting(true);
    setServerError(null);
    try {
      await jobService.updateJob(jobId, payload);
      navigate(`/jobs/${jobId}`, { replace: true });
    } catch (err) {
      setServerError(extractErrorMessage(err, "Failed to save changes. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Edit Job</h1>

      {isLoading && (
        <div className="flex justify-center py-8">
          <Spinner />
        </div>
      )}

      {!isLoading && loadError && <Alert variant="error">{loadError}</Alert>}

      {!isLoading && !loadError && job && (
        <JobForm
          defaultValues={job}
          onSubmit={handleSubmit}
          isSubmitting={isSubmitting}
          serverError={serverError}
          submitLabel="Save Changes"
        />
      )}
    </div>
  );
}
