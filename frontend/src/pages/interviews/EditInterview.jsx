import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import * as interviewService from "../../services/interviewService";
import InterviewForm from "../../components/interviews/InterviewForm";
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
 * EditInterview page — reschedule/edit an existing interview.
 *
 * NOTE: this route ("/interviews/:interviewId/edit") is not yet
 * registered in AppRoutes.jsx / ROUTE_PATHS — routing was explicitly
 * out of scope for this task. The Edit link on InterviewDetails points
 * here regardless.
 */
export default function EditInterview() {
  const { interviewId } = useParams();
  const navigate = useNavigate();

  const [interview, setInterview] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [serverError, setServerError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setLoadError(null);

    interviewService
      .getInterviewById(interviewId)
      .then(({ data }) => {
        if (!cancelled) setInterview(data?.data ?? null);
      })
      .catch((err) => {
        if (!cancelled) setLoadError(extractErrorMessage(err, "Failed to load this interview."));
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [interviewId]);

  const handleSubmit = async (payload) => {
    setIsSubmitting(true);
    setServerError(null);
    try {
      await interviewService.updateInterview(interviewId, payload);
      navigate(`/interviews/${interviewId}`, { replace: true });
    } catch (err) {
      setServerError(extractErrorMessage(err, "Failed to save changes. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Edit Interview</h1>

      {isLoading && (
        <div className="flex justify-center py-8">
          <Spinner />
        </div>
      )}

      {!isLoading && loadError && <Alert variant="error">{loadError}</Alert>}

      {!isLoading && !loadError && interview && (
        <InterviewForm
          defaultValues={interview}
          isEdit
          onSubmit={handleSubmit}
          isSubmitting={isSubmitting}
          serverError={serverError}
          submitLabel="Save Changes"
        />
      )}
    </div>
  );
}
