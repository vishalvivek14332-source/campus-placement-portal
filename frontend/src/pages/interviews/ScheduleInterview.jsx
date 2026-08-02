import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import * as interviewService from "../../services/interviewService";
import InterviewForm from "../../components/interviews/InterviewForm";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * ScheduleInterview page — schedule a new interview round.
 *
 * Accepts an optional ?applicationId=123 query param (e.g. linked from
 * an application details page) to pre-fill the Application ID field.
 *
 * NOTE: this route ("/interviews/schedule") is not yet registered in
 * AppRoutes.jsx / ROUTE_PATHS — routing was explicitly out of scope
 * for this task.
 */
export default function ScheduleInterview() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const fixedApplicationId = searchParams.get("applicationId") ?? undefined;

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [serverError, setServerError] = useState(null);

  const handleSubmit = async (payload) => {
    setIsSubmitting(true);
    setServerError(null);
    try {
      const { data } = await interviewService.scheduleInterview(payload);
      const created = data?.data;
      navigate(created?.id ? `/interviews/${created.id}` : "/interviews", { replace: true });
    } catch (err) {
      setServerError(extractErrorMessage(err, "Failed to schedule interview. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Schedule Interview</h1>
      <InterviewForm
        fixedApplicationId={fixedApplicationId}
        onSubmit={handleSubmit}
        isSubmitting={isSubmitting}
        serverError={serverError}
        submitLabel="Schedule Interview"
      />
    </div>
  );
}
