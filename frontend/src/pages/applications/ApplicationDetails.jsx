import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as applicationService from "../../services/applicationService";
import * as interviewService from "../../services/interviewService";

import ApplicationDetailsCard from "../../components/applications/ApplicationDetailsCard";
import ApplicationTimeline from "../../components/applications/ApplicationTimeline";

const STATUS_OPTIONS = ["applied", "under_review", "shortlisted", "interview_scheduled", "selected", "rejected"];
const TERMINAL_STATUSES = ["selected", "rejected"];

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

function formatStatusLabel(status) {
  return status.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * ApplicationDetails page — full application view.
 *
 * Student: can withdraw the application, unless it's already in a
 * terminal state (selected/rejected).
 * Company: can update the application status via a select + confirm
 * (the backend's state machine is the source of truth on which
 * transitions are legal — invalid choices simply surface a server
 * error rather than being pre-validated client-side).
 * Admin: read-only overview, no actions.
 *
 * Interview info (if any) is fetched via the role-appropriate,
 * already-existing interview service function, filtered to this
 * application — not a full Interview module, just an embedded
 * read-only snippet.
 *
 * NOTE: assumes application.status_history (or .history) holds the
 * ApplicationStatusHistory entries; adjust if the backend's actual
 * response shape differs.
 */
export default function ApplicationDetails() {
  const { applicationId } = useParams();
  const navigate = useNavigate();
  const { role } = useAuth();

  const [application, setApplication] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const [interview, setInterview] = useState(null);

  const [nextStatus, setNextStatus] = useState("");
  const [isUpdatingStatus, setIsUpdatingStatus] = useState(false);
  const [statusError, setStatusError] = useState(null);

  const [isWithdrawing, setIsWithdrawing] = useState(false);
  const [withdrawError, setWithdrawError] = useState(null);

  const loadApplication = () =>
    applicationService
      .getApplicationById(applicationId)
      .then(({ data }) => setApplication(data?.data ?? null))
      .catch((err) => setError(extractErrorMessage(err, "Failed to load this application.")));

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setError(null);

    loadApplication().finally(() => {
      if (!cancelled) setIsLoading(false);
    });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [applicationId]);

  useEffect(() => {
    let cancelled = false;
    const params = { application_id: applicationId, per_page: 1 };

    let fetchFn;
    if (role === ROLES.STUDENT) fetchFn = interviewService.listStudentInterviews;
    else if (role === ROLES.COMPANY) fetchFn = interviewService.listCompanyInterviews;
    else if (role === ROLES.ADMIN) fetchFn = interviewService.searchInterviews;

    if (!fetchFn) return undefined;

    fetchFn(params)
      .then(({ data }) => {
        if (!cancelled) setInterview(data?.data?.items?.[0] ?? null);
      })
      .catch(() => {
        /* Non-fatal — interview section just stays empty. */
      });

    return () => {
      cancelled = true;
    };
  }, [role, applicationId]);

  const handleWithdraw = async () => {
    setIsWithdrawing(true);
    setWithdrawError(null);
    try {
      await applicationService.withdrawApplication(applicationId);
      await loadApplication();
    } catch (err) {
      setWithdrawError(extractErrorMessage(err, "Failed to withdraw application."));
    } finally {
      setIsWithdrawing(false);
    }
  };

  const handleStatusUpdate = async () => {
    if (!nextStatus) return;
    setIsUpdatingStatus(true);
    setStatusError(null);
    try {
      await applicationService.updateApplicationStatus(applicationId, { status: nextStatus });
      await loadApplication();
      setNextStatus("");
    } catch (err) {
      setStatusError(extractErrorMessage(err, "Failed to update application status."));
    } finally {
      setIsUpdatingStatus(false);
    }
  };

  if (isLoading) {
    return <p className="mx-auto max-w-3xl px-4 py-8 text-sm text-gray-400">Loading application…</p>;
  }

  if (error) {
    return (
      <p className="mx-auto max-w-3xl rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
        {error}
      </p>
    );
  }

  const history = application?.status_history ?? application?.history ?? [];
  const canWithdraw = role === ROLES.STUDENT && !TERMINAL_STATUSES.includes(application?.status);

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8">
      <ApplicationDetailsCard application={application} />

      {interview && (
        <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">Interview</h2>
          <dl className="mt-2 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="font-medium text-gray-500">Round</dt>
              <dd className="text-gray-700">{interview.round_number}</dd>
            </div>
            <div>
              <dt className="font-medium text-gray-500">Status</dt>
              <dd className="text-gray-700">{formatStatusLabel(interview.status ?? "")}</dd>
            </div>
            <div>
              <dt className="font-medium text-gray-500">Scheduled At</dt>
              <dd className="text-gray-700">
                {interview.scheduled_at ? new Date(interview.scheduled_at).toLocaleString() : "—"}
              </dd>
            </div>
            <div>
              <dt className="font-medium text-gray-500">Mode</dt>
              <dd className="capitalize text-gray-700">{interview.mode?.replace("_", " ") ?? "—"}</dd>
            </div>
          </dl>
        </section>
      )}

      <ApplicationTimeline history={history} />

      {role === ROLES.STUDENT && (
        <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          {withdrawError && <p className="mb-3 text-sm text-red-600">{withdrawError}</p>}
          <button
            type="button"
            onClick={handleWithdraw}
            disabled={!canWithdraw || isWithdrawing}
            className="rounded-md bg-red-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isWithdrawing ? "Withdrawing…" : "Withdraw Application"}
          </button>
          {!canWithdraw && (
            <p className="mt-2 text-xs text-gray-400">
              This application can no longer be withdrawn.
            </p>
          )}
        </section>
      )}

      {role === ROLES.COMPANY && (
        <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">Update Status</h2>
          {statusError && <p className="mt-2 text-sm text-red-600">{statusError}</p>}
          <div className="mt-3 flex gap-3">
            <select
              value={nextStatus}
              onChange={(e) => setNextStatus(e.target.value)}
              className="rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            >
              <option value="">Select new status…</option>
              {STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {formatStatusLabel(status)}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={handleStatusUpdate}
              disabled={!nextStatus || isUpdatingStatus}
              className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isUpdatingStatus ? "Updating…" : "Update"}
            </button>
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
