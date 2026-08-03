import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate, useParams, Link } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as interviewService from "../../services/interviewService";

import InterviewDetailsCard from "../../components/interviews/InterviewDetailsCard";
import InterviewTimeline from "../../components/interviews/InterviewTimeline";
import Card from "../../components/ui/Card";
import Input from "../../components/ui/Input";
import Select from "../../components/ui/Select";
import Textarea from "../../components/ui/Textarea";
import Button from "../../components/ui/Button";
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
    return (
      <div className="mx-auto flex max-w-3xl justify-center px-4 py-8">
        <Spinner />
      </div>
    );
  }

  if (error) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8">
        <Alert variant="error">{error}</Alert>
      </div>
    );
  }

  const isCompany = role === ROLES.COMPANY;
  const isFrozen = interview?.status === "completed" || interview?.status === "cancelled";

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8">
      <InterviewDetailsCard interview={interview} />
      <InterviewTimeline interview={interview} />

      {isCompany && (
        <Card title="Actions">
          {cancelError && <Alert variant="error" className="mt-2">{cancelError}</Alert>}
          {completeError && <Alert variant="error" className="mt-2">{completeError}</Alert>}

          <div className="mt-3 flex flex-wrap gap-3">
            <Link
              to={`/interviews/${interviewId}/edit`}
              className={isFrozen ? "pointer-events-none opacity-50" : undefined}
            >
              <Button variant="outline">Edit</Button>
            </Link>
            <Button variant="danger" onClick={handleCancel} disabled={isFrozen} isLoading={isCancelling}>
              {isCancelling ? "Cancelling…" : "Cancel Interview"}
            </Button>
            <Button variant="success" onClick={handleComplete} disabled={isFrozen} isLoading={isCompleting}>
              {isCompleting ? "Completing…" : "Complete Interview"}
            </Button>
          </div>
        </Card>
      )}

      {isCompany && (
        <Card title="Record Feedback">
          {feedbackError && <Alert variant="error" className="mt-2">{feedbackError}</Alert>}
          {feedbackSuccess && <Alert variant="success" className="mt-2">Feedback recorded.</Alert>}

          <form onSubmit={handleFeedbackSubmit(submitFeedback)} className="mt-4 space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input id="score" type="number" step="0.1" min="0" max="10" label="Score (0–10)" {...registerFeedback("score")} />
              <Input id="result" type="text" label="Result" placeholder="pass / fail" {...registerFeedback("result")} />
              <div className="sm:col-span-2">
                <Textarea id="feedback" label="Feedback" rows={3} {...registerFeedback("feedback")} />
              </div>
              <div className="sm:col-span-2">
                <Textarea id="internal_notes" label="Internal Notes" rows={2} {...registerFeedback("internal_notes")} />
              </div>
              <Select id="application_status" label="Move Application To (optional)" {...registerFeedback("application_status")}>
                <option value="">No change</option>
                <option value="selected">Selected</option>
                <option value="rejected">Rejected</option>
              </Select>
            </div>

            <Button type="submit" isLoading={isFeedbackSubmitting}>
              {isFeedbackSubmitting ? "Saving…" : "Save Feedback"}
            </Button>
          </form>
        </Card>
      )}

      <Button variant="ghost" onClick={() => navigate(-1)}>
        ← Back
      </Button>
    </div>
  );
}
