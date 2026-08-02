import { useState } from "react";
import { useNavigate } from "react-router-dom";

import * as jobService from "../../services/jobService";
import JobForm from "../../components/jobs/JobForm";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * CreateJob page — post a new job posting.
 *
 * NOTE: this route ("/jobs/create") is not yet registered in
 * AppRoutes.jsx / ROUTE_PATHS — routing was explicitly out of scope
 * for this task. Links to it (JobList's "Post New Job" button) will
 * need routing wired up separately for this page to be reachable.
 */
export default function CreateJob() {
  const navigate = useNavigate();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [serverError, setServerError] = useState(null);

  const handleSubmit = async (payload) => {
    setIsSubmitting(true);
    setServerError(null);
    try {
      const { data } = await jobService.createJob(payload);
      const created = data?.data;
      navigate(created?.id ? `/jobs/${created.id}` : "/jobs", { replace: true });
    } catch (err) {
      setServerError(extractErrorMessage(err, "Failed to create job. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Post a New Job</h1>
      <JobForm
        onSubmit={handleSubmit}
        isSubmitting={isSubmitting}
        serverError={serverError}
        submitLabel="Post Job"
      />
    </div>
  );
}
