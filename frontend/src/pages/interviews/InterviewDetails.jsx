import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate, useParams, Link } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as interviewService from "../../services/interviewService";

import InterviewDetailsCard from "../../components/interviews/InterviewDetailsCard";
import InterviewTimeline from "../../components/interviews/InterviewTimeline";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";

/**
 * InterviewDetails page — full interview view.
 *
 * Student / Admin: read-only.
 * Company: Edit link, Cancel, Complete, and an inline Record Feedback
 * form (score / feedback / internal notes / result / optional
 * application status change) — the feedback form isn't a separate
 * requested component, so it's built inline here using react-hook-form
 * directly against interviewService.recordInterviewFeedback().
 */
export default function InterviewDetails() {
  const { interviewId } = useParams();
  const navigate = useNavigate();
  const { role } = useAuth();

  const [interview, setInterview] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const [isCancelling, setIsCancelling] = useState(false);
  const [cancelError, setCancelError] = useState(null);

  const [isCompleting, setIsCompleting] = useState(false);
  const [completeError, setCompleteError] = useState(null);

  const [feedbackError, setFeedbackError] = useState(null);
  const [feedbackSuccess, setFeedbackSuccess] = useState(false);

  const {
    register: registerFeedback,
    handleSubmit: handleFeedbackSubmit,
    formState: { isSubmitting: isFeedbackSubmitting },
  } = useForm();

  const loadInterview = () =>
    interviewService
      .getInterviewById(interviewId)
      .then(({ data }) => setInterview(data?.data ?? null))
      .catch((err) => setError(extractErrorMessage(err, "Failed to load this interview.")));

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setError(null);

    loadInterview().finally(() => {
      if (!cancelled) setIsLoading(false);
    });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interviewId]);

  const handleCancel = async () => {
    const reason = window.prompt("Reason for cancelling this interview (optional):") ?? undefined;
    setIsCancelling(true);
    setCancelError(null);
    try {
      await interviewService.cancelInterview(interviewId, reason || undefined);
      await loadInterview();
    } catch (err) {
      setCancelError(extractErrorMessage(err, "Failed to cancel interview."));
    } finally {
      setIsCancelling(false);
    }
  };

  const handleComplete = async () => {
    setIsCompleting(true);
    setCompleteError(null);
    try {
      await interviewService.completeInterview(interviewId);
      await loadInterview();
    } catch (err) {
      setCompleteError(extractErrorMessage(err, "Failed to mark interview as completed."));
    } finally {
      setIsCompleting(false);
    }
  };

  const submitFeedback = async (formData) => {
    setFeedbackError(null);
    setFeedbackSuccess(false);
    try {
      const payload = {
        score: formData.score ? Number(formData.score) : undefined,
        feedback: formData.feedback || undefined,
        internal_notes: formData.internal_notes || undefined,
        result: formData.result || undefined,
        application_status: formData.application_status || undefined,
      };
      await interviewService.recordInterviewFeedback(interviewId, payload);
      setFeedbackSuccess(true);
      await loadInterview();
    } catch (err) {
      setFeedbackError(extractErrorMessage(err, "Failed to record feedback."));
    }
  };

  if (isLoading) {
    return <p className="mx-auto max-w-3xl px-4 py-8 text-sm text-gray-400">Loading interview…</p>;
  }

  if (error) {
    return (
      <p className="mx-auto max-w-3xl rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
        {error}
      </p>
    );
  }

  const isCompany = role === ROLES.COMPANY;
  const isFrozen = interview?.status === "completed" || interview?.status === "cancelled";

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8">
      <InterviewDetailsCard interview={interview} />
      <InterviewTimeline interview={interview} />

      {isCompany && (
        <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">Actions</h2>
          {cancelError && <p className="mt-2 text-sm text-red-600">{cancelError}</p>}
          {completeError && <p className="mt-2 text-sm text-red-600">{completeError}</p>}

          <div className="mt-3 flex flex-wrap gap-3">
            <Link
              to={`/interviews/${interviewId}/edit`}
              className={`rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 ${
                isFrozen ? "pointer-events-none opacity-50" : ""
              }`}
            >
              Edit
            </Link>
            <button
              type="button"
              onClick={handleCancel}
              disabled={isFrozen || isCancelling}
              className="rounded-md bg-red-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isCancelling ? "Cancelling…" : "Cancel Interview"}
            </button>
            <button
              type="button"
              onClick={handleComplete}
              disabled={isFrozen || isCompleting}
              className="rounded-md bg-green-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-green-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isCompleting ? "Completing…" : "Complete Interview"}
            </button>
          </div>
        </section>
      )}

      {isCompany && (
        <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">Record Feedback</h2>

          {feedbackError && <p className="mt-2 text-sm text-red-600">{feedbackError}</p>}
          {feedbackSuccess && <p className="mt-2 text-sm text-green-600">Feedback recorded.</p>}

          <form onSubmit={handleFeedbackSubmit(submitFeedback)} className="mt-4 space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="score" className={labelClass}>
                  Score (0–10)
                </label>
                <input
                  id="score"
                  type="number"
                  step="0.1"
                  min="0"
                  max="10"
                  className={inputClass}
                  {...registerFeedback("score")}
                />
              </div>
              <div>
                <label htmlFor="result" className={labelClass}>
                  Result
                </label>
                <input id="result" type="text" placeholder="pass / fail" className={inputClass} {...registerFeedback("result")} />
              </div>
              <div className="sm:col-span-2">
                <label htmlFor="feedback" className={labelClass}>
                  Feedback
                </label>
                <textarea id="feedback" rows={3} className={inputClass} {...registerFeedback("feedback")} />
              </div>
              <div className="sm:col-span-2">
                <label htmlFor="internal_notes" className={labelClass}>
                  Internal Notes
                </label>
                <textarea id="internal_notes" rows={2} className={inputClass} {...registerFeedback("internal_notes")} />
              </div>
              <div>
                <label htmlFor="application_status" className={labelClass}>
                  Move Application To (optional)
                </label>
                <select id="application_status" className={inputClass} {...registerFeedback("application_status")}>
                  <option value="">No change</option>
                  <option value="selected">Selected</option>
                  <option value="rejected">Rejected</option>
                </select>
              </div>
            </div>

            <button
              type="submit"
              disabled={isFeedbackSubmitting}
              className="rounded-md bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isFeedbackSubmitting ? "Saving…" : "Save Feedback"}
            </button>
          </form>
        </section>
      )}

      <button type="button" onClick={() => navigate(-1)} className="text-sm text-indigo-600 hover:text-indigo-500">
        ← Back
      </button>
    </div>
  );
}
