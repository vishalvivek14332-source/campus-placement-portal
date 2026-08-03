import { useForm } from "react-hook-form";

import Card from "../ui/Card";
import Input from "../ui/Input";
import Select from "../ui/Select";
import Button from "../ui/Button";
import Alert from "../ui/Alert";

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
      {serverError && <Alert variant="error">{serverError}</Alert>}

      <Card title="Interview Details">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Input
            id="application_id"
            type="number"
            label="Application ID"
            disabled={isEdit}
            error={errors.application_id?.message}
            {...register("application_id", {
              required: !isEdit && "Application ID is required.",
              min: { value: 1, message: "Enter a valid application ID." },
            })}
          />

          <Input
            id="interviewer_id"
            type="number"
            label="Interviewer ID"
            error={errors.interviewer_id?.message}
            {...register("interviewer_id", { min: { value: 1, message: "Enter a valid interviewer ID." } })}
          />

          <Input
            id="round_number"
            type="number"
            label="Round Number"
            disabled={isEdit}
            error={errors.round_number?.message}
            helperText={isEdit ? "Round number can't be changed after scheduling." : undefined}
            {...register("round_number", {
              required: !isEdit && "Round number is required.",
              min: { value: 1, message: "Round number must be at least 1." },
            })}
          />

          <Input
            id="round_name"
            type="text"
            label="Round Name"
            placeholder="e.g. Technical Round 1"
            error={errors.round_name?.message}
            {...register("round_name")}
          />

          <Select
            id="mode"
            label="Interview Mode"
            error={errors.mode?.message}
            {...register("mode", { required: "Interview mode is required." })}
          >
            {MODES.map((m) => (
              <option key={m} value={m}>
                {m.replace("_", " ")}
              </option>
            ))}
          </Select>

          <Input
            id="duration_minutes"
            type="number"
            label="Duration (minutes)"
            error={errors.duration_minutes?.message}
            {...register("duration_minutes", { min: { value: 1, message: "Duration must be greater than 0." } })}
          />

          <Input
            id="interview_date"
            type="date"
            label="Interview Date"
            error={errors.interview_date?.message}
            {...register("interview_date", { required: "Interview date is required." })}
          />

          <Input
            id="interview_time"
            type="time"
            step="60"
            label="Interview Time"
            error={errors.interview_time?.message}
            {...register("interview_time", { required: "Interview time is required." })}
          />

          {(mode === "online" || mode === "hybrid") && (
            <Input
              id="meeting_link"
              type="text"
              label="Meeting Link"
              placeholder="https://meet.example.com/..."
              error={errors.meeting_link?.message}
              {...register("meeting_link", {
                required: mode === "online" && "Meeting link is required for online interviews.",
                pattern: { value: URL_PATTERN, message: "Enter a valid URL." },
              })}
            />
          )}

          {(mode === "in_person" || mode === "hybrid") && (
            <Input
              id="venue"
              type="text"
              label="Venue"
              placeholder="Block A, Room 101"
              error={errors.venue?.message}
              {...register("venue", {
                required: mode === "in_person" && "Venue is required for in-person interviews.",
              })}
            />
          )}
        </div>
      </Card>

      <Button type="submit" isLoading={isSubmitting}>
        {isSubmitting ? "Saving…" : submitLabel}
      </Button>
    </form>
  );
}
