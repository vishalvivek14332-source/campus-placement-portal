/**
 * InterviewTimeline — derived milestone timeline: Scheduled, Completed,
 * Cancelled, Feedback Submitted.
 *
 * NOTE: unlike Application (which has a real ApplicationStatusHistory
 * audit table), Interview has no equivalent history table in the
 * backend. This timeline is therefore *derived* from the single
 * interview object's own fields rather than fetched as a separate
 * history list:
 *   - Scheduled          -> always shown, timestamp = created_at
 *   - Completed           -> shown if status === "completed" or
 *                            completed_at is set, timestamp = completed_at
 *   - Cancelled           -> shown if status === "cancelled",
 *                            timestamp = updated_at (best available proxy),
 *                            includes cancelled_reason if present
 *   - Feedback Submitted -> shown if score / feedback / result is set,
 *                            timestamp = updated_at (best available proxy,
 *                            there is no dedicated feedback_submitted_at
 *                            field)
 *
 * Adjust here if the backend ever adds real per-event timestamps.
 *
 * @param {{ interview?: object, isLoading?: boolean, error?: string|null }} props
 */
export default function InterviewTimeline({ interview, isLoading = false, error = null }) {
  if (isLoading) {
    return (
      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Timeline</h2>
        <div className="mt-3 space-y-2">
          <div className="h-4 w-full animate-pulse rounded bg-gray-200" />
          <div className="h-4 w-3/4 animate-pulse rounded bg-gray-200" />
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Timeline</h2>
        <p className="mt-2 text-sm text-red-600">{error}</p>
      </section>
    );
  }

  if (!interview) return null;

  const hasFeedback = interview.score != null || Boolean(interview.feedback) || Boolean(interview.result);
  const isCompleted = interview.status === "completed" || Boolean(interview.completed_at);
  const isCancelled = interview.status === "cancelled";

  const milestones = [
    {
      key: "scheduled",
      label: "Scheduled",
      timestamp: interview.created_at,
      done: true,
    },
    {
      key: "completed",
      label: "Completed",
      timestamp: interview.completed_at,
      done: isCompleted,
    },
    {
      key: "cancelled",
      label: "Cancelled",
      timestamp: interview.updated_at,
      done: isCancelled,
      detail: interview.cancelled_reason,
    },
    {
      key: "feedback",
      label: "Feedback Submitted",
      timestamp: interview.updated_at,
      done: hasFeedback,
    },
  ].filter((m) => m.done);

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Timeline</h2>

      {milestones.length === 0 ? (
        <p className="mt-2 text-sm text-gray-400">No milestones yet.</p>
      ) : (
        <ol className="mt-4 space-y-4 border-l border-gray-200 pl-4">
          {milestones.map((milestone) => (
            <li key={milestone.key} className="relative">
              <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-indigo-500" />
              <p className="text-sm font-medium text-gray-900">{milestone.label}</p>
              <p className="text-xs text-gray-500">
                {milestone.timestamp ? new Date(milestone.timestamp).toLocaleString() : "—"}
              </p>
              {milestone.detail && <p className="mt-1 text-sm text-gray-600">{milestone.detail}</p>}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
