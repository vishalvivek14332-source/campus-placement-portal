import { useForm } from "react-hook-form";

const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";
const errorClass = "mt-1 text-sm text-red-600";
const URL_PATTERN = /^https?:\/\/.+\..+/;

const MODES = ["online", "in_person", "hybrid"];

function toDateInputValue(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString().slice(0, 10);
}

function toTimeInputValue(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString().slice(11, 19);
}

/**
 * InterviewForm — shared schedule/edit form for an interview.
 *
 * Pass `defaultValues` (an interview object, with `isEdit=true`) when
 * editing; omit both to schedule a new one. The parent page owns the
 * actual interviewService.scheduleInterview() / updateInterview()
 * call — this component only validates and hands back the submitted
 * payload via `onSubmit`.
 *
 * Mirrors the backend's ScheduleInterviewSchema / UpdateInterviewSchema
 * exactly:
 *   - interview_date + interview_time are combined server-side into
 *     scheduled_at; sent here as separate YYYY-MM-DD / HH:MM:SS values.
 *   - online mode requires meeting_link; in_person requires venue;
 *     hybrid requires at least one of the two.
 *   - round_number is only sent when scheduling — the backend's
 *     update_interview() does not accept changes to round_number, so
 *     that field is disabled (not submitted) in edit mode.
 *   - application_id is only sent when scheduling — an existing
 *     interview's application can't be changed.
 *
 * @param {{
 *   defaultValues?: object,
 *   isEdit?: boolean,
 *   fixedApplicationId?: number|string,
 *   onSubmit: (payload: object) => void|Promise<void>,
 *   isSubmitting?: boolean,
 *   serverError?: string|null,
 *   submitLabel?: string,
 * }} props
 */
export default function InterviewForm({
  defaultValues,
  isEdit = false,
  fixedApplicationId,
  onSubmit,
  isSubmitting = false,
  serverError = null,
  submitLabel = "Save",
}) {
  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm({
    defaultValues: {
      application_id: defaultValues?.application_id ?? fixedApplicationId ?? "",
      interviewer_id: defaultValues?.interviewer_id ?? "",
      round_number: defaultValues?.round_number ?? 1,
      round_name: defaultValues?.round_name ?? "",
      mode: defaultValues?.mode ?? "online",
      interview_date: toDateInputValue(defaultValues?.scheduled_at),
      interview_time: toTimeInputValue(defaultValues?.scheduled_at),
      duration_minutes: defaultValues?.duration_minutes ?? "",
      meeting_link: defaultValues?.meeting_link ?? "",
      venue: defaultValues?.venue ?? "",
    },
  });

  const mode = watch("mode");

  const submit = (formData) => {
    const payload = {
      interviewer_id: formData.interviewer_id ? Number(formData.interviewer_id) : null,
      round_name: formData.round_name || null,
      mode: formData.mode,
      interview_date: formData.interview_date,
      interview_time: `${formData.interview_time}:00`.slice(0, 8),
      duration_minutes: formData.duration_minutes ? Number(formData.duration_minutes) : null,
      meeting_link: formData.meeting_link || null,
      venue: formData.venue || null,
    };

    if (!isEdit) {
      payload.application_id = Number(formData.application_id);
      payload.round_number = Number(formData.round_number) || 1;
    }

    return onSubmit(payload);
  };

  return (
    <form onSubmit={handleSubmit(submit)} noValidate className="space-y-6">
      {serverError && (
        <div className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
          {serverError}
        </div>
      )}

      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Interview Details</h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="application_id" className={labelClass}>
              Application ID
            </label>
            <input
              id="application_id"
              type="number"
              disabled={isEdit}
              className={`${inputClass} ${isEdit ? "cursor-not-allowed bg-gray-100 text-gray-500" : ""}`}
              {...register("application_id", {
                required: !isEdit && "Application ID is required.",
                min: { value: 1, message: "Enter a valid application ID." },
              })}
            />
            {errors.application_id && <p className={errorClass}>{errors.application_id.message}</p>}
          </div>

          <div>
            <label htmlFor="interviewer_id" className={labelClass}>
              Interviewer ID
            </label>
            <input
              id="interviewer_id"
              type="number"
              className={inputClass}
              {...register("interviewer_id", {
                min: { value: 1, message: "Enter a valid interviewer ID." },
              })}
            />
            {errors.interviewer_id && <p className={errorClass}>{errors.interviewer_id.message}</p>}
          </div>

          <div>
            <label htmlFor="round_number" className={labelClass}>
              Round Number
            </label>
            <input
              id="round_number"
              type="number"
              disabled={isEdit}
              className={`${inputClass} ${isEdit ? "cursor-not-allowed bg-gray-100 text-gray-500" : ""}`}
              {...register("round_number", {
                required: !isEdit && "Round number is required.",
                min: { value: 1, message: "Round number must be at least 1." },
              })}
            />
            {errors.round_number && <p className={errorClass}>{errors.round_number.message}</p>}
            {isEdit && (
              <p className="mt-1 text-xs text-gray-400">Round number can&apos;t be changed after scheduling.</p>
            )}
          </div>

          <div>
            <label htmlFor="round_name" className={labelClass}>
              Round Name
            </label>
            <input
              id="round_name"
              type="text"
              placeholder="e.g. Technical Round 1"
              className={inputClass}
              {...register("round_name")}
            />
            {errors.round_name && <p className={errorClass}>{errors.round_name.message}</p>}
          </div>

          <div>
            <label htmlFor="mode" className={labelClass}>
              Interview Mode
            </label>
            <select
              id="mode"
              className={inputClass}
              {...register("mode", { required: "Interview mode is required." })}
            >
              {MODES.map((m) => (
                <option key={m} value={m}>
                  {m.replace("_", " ")}
                </option>
              ))}
            </select>
            {errors.mode && <p className={errorClass}>{errors.mode.message}</p>}
          </div>

          <div>
            <label htmlFor="duration_minutes" className={labelClass}>
              Duration (minutes)
            </label>
            <input
              id="duration_minutes"
              type="number"
              className={inputClass}
              {...register("duration_minutes", {
                min: { value: 1, message: "Duration must be greater than 0." },
              })}
            />
            {errors.duration_minutes && <p className={errorClass}>{errors.duration_minutes.message}</p>}
          </div>

          <div>
            <label htmlFor="interview_date" className={labelClass}>
              Interview Date
            </label>
            <input
              id="interview_date"
              type="date"
              className={inputClass}
              {...register("interview_date", { required: "Interview date is required." })}
            />
            {errors.interview_date && <p className={errorClass}>{errors.interview_date.message}</p>}
          </div>

          <div>
            <label htmlFor="interview_time" className={labelClass}>
              Interview Time
            </label>
            <input
              id="interview_time"
              type="time"
              step="60"
              className={inputClass}
              {...register("interview_time", { required: "Interview time is required." })}
            />
            {errors.interview_time && <p className={errorClass}>{errors.interview_time.message}</p>}
          </div>

          {(mode === "online" || mode === "hybrid") && (
            <div>
              <label htmlFor="meeting_link" className={labelClass}>
                Meeting Link
              </label>
              <input
                id="meeting_link"
                type="text"
                placeholder="https://meet.example.com/..."
                className={inputClass}
                {...register("meeting_link", {
                  required: mode === "online" && "Meeting link is required for online interviews.",
                  pattern: { value: URL_PATTERN, message: "Enter a valid URL." },
                })}
              />
              {errors.meeting_link && <p className={errorClass}>{errors.meeting_link.message}</p>}
            </div>
          )}

          {(mode === "in_person" || mode === "hybrid") && (
            <div>
              <label htmlFor="venue" className={labelClass}>
                Venue
              </label>
              <input
                id="venue"
                type="text"
                placeholder="Block A, Room 101"
                className={inputClass}
                {...register("venue", {
                  required: mode === "in_person" && "Venue is required for in-person interviews.",
                })}
              />
              {errors.venue && <p className={errorClass}>{errors.venue.message}</p>}
            </div>
          )}
        </div>
      </section>

      <button
        type="submit"
        disabled={isSubmitting}
        className="rounded-md bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm
                   hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500
                   focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isSubmitting ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}
