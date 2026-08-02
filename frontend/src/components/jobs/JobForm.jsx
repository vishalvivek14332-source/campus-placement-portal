import { useForm } from "react-hook-form";

const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";
const errorClass = "mt-1 text-sm text-red-600";

const JOB_TYPES = ["full_time", "part_time", "internship", "contract"];
const STATUSES = ["open", "closed"];

function toDateInputValue(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString().slice(0, 10);
}

/**
 * JobForm — shared create/edit form for a job posting.
 *
 * Pass `defaultValues` (a job object) when editing; omit it to create
 * a new job. The parent page owns the actual jobService.createJob() /
 * updateJob() call — this component only validates and hands back the
 * submitted payload via `onSubmit`.
 *
 * NOTE: field names (salary_min/salary_max, min_cgpa, max_backlogs,
 * eligible_departments/batches/degrees as comma-separated input,
 * application_deadline) mirror the Job model as best known; adjust if
 * the backend's actual job schema field names differ.
 *
 * @param {{
 *   defaultValues?: object,
 *   onSubmit: (payload: object) => void|Promise<void>,
 *   isSubmitting?: boolean,
 *   serverError?: string|null,
 *   submitLabel?: string,
 * }} props
 */
export default function JobForm({
  defaultValues,
  onSubmit,
  isSubmitting = false,
  serverError = null,
  submitLabel = "Save Job",
}) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    defaultValues: {
      title: defaultValues?.title ?? "",
      description: defaultValues?.description ?? "",
      requirements: defaultValues?.requirements ?? "",
      location: defaultValues?.location ?? "",
      job_type: defaultValues?.job_type ?? "full_time",
      status: defaultValues?.status ?? "open",
      salary_min: defaultValues?.salary_min ?? "",
      salary_max: defaultValues?.salary_max ?? "",
      application_deadline: toDateInputValue(defaultValues?.application_deadline),
      openings: defaultValues?.openings ?? 1,
      min_cgpa: defaultValues?.min_cgpa ?? "",
      max_backlogs: defaultValues?.max_backlogs ?? 0,
      eligible_departments: (defaultValues?.eligible_departments ?? defaultValues?.eligible_departments_list ?? []).join(", "),
      eligible_batches: (defaultValues?.eligible_batches ?? defaultValues?.eligible_batches_list ?? []).join(", "),
      eligible_degrees: (defaultValues?.eligible_degrees ?? defaultValues?.eligible_degrees_list ?? []).join(", "),
    },
  });

  const submit = (formData) => {
    const payload = {
      title: formData.title,
      description: formData.description,
      requirements: formData.requirements || null,
      location: formData.location,
      job_type: formData.job_type,
      status: formData.status,
      salary_min: Number(formData.salary_min),
      salary_max: Number(formData.salary_max),
      application_deadline: formData.application_deadline,
      openings: Number(formData.openings) || 1,
      min_cgpa: Number(formData.min_cgpa),
      max_backlogs: Number(formData.max_backlogs) || 0,
      eligible_departments: formData.eligible_departments
        ? formData.eligible_departments.split(",").map((s) => s.trim()).filter(Boolean)
        : [],
      eligible_batches: formData.eligible_batches
        ? formData.eligible_batches.split(",").map((s) => Number(s.trim())).filter((n) => !Number.isNaN(n))
        : [],
      eligible_degrees: formData.eligible_degrees
        ? formData.eligible_degrees.split(",").map((s) => s.trim()).filter(Boolean)
        : [],
    };
    return onSubmit(payload);
  };

  return (
    <form onSubmit={handleSubmit(submit)} noValidate className="space-y-6">
      {serverError && (
        <div className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
          {serverError}
        </div>
      )}

      {/* ---- Basic details ---- */}
      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Job Details</h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label htmlFor="title" className={labelClass}>
              Title
            </label>
            <input
              id="title"
              type="text"
              className={inputClass}
              {...register("title", { required: "Title is required." })}
            />
            {errors.title && <p className={errorClass}>{errors.title.message}</p>}
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="description" className={labelClass}>
              Description
            </label>
            <textarea
              id="description"
              rows={5}
              className={inputClass}
              {...register("description", { required: "Description is required." })}
            />
            {errors.description && <p className={errorClass}>{errors.description.message}</p>}
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="requirements" className={labelClass}>
              Requirements
            </label>
            <textarea id="requirements" rows={3} className={inputClass} {...register("requirements")} />
          </div>

          <div>
            <label htmlFor="location" className={labelClass}>
              Location
            </label>
            <input
              id="location"
              type="text"
              className={inputClass}
              {...register("location", { required: "Location is required." })}
            />
            {errors.location && <p className={errorClass}>{errors.location.message}</p>}
          </div>

          <div>
            <label htmlFor="job_type" className={labelClass}>
              Job Type
            </label>
            <select
              id="job_type"
              className={inputClass}
              {...register("job_type", { required: "Job type is required." })}
            >
              {JOB_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type.replace("_", " ")}
                </option>
              ))}
            </select>
            {errors.job_type && <p className={errorClass}>{errors.job_type.message}</p>}
          </div>

          <div>
            <label htmlFor="status" className={labelClass}>
              Status
            </label>
            <select
              id="status"
              className={inputClass}
              {...register("status", { required: "Status is required." })}
            >
              {STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status === "open" ? "Open" : "Closed"}
                </option>
              ))}
            </select>
            {errors.status && <p className={errorClass}>{errors.status.message}</p>}
          </div>

          <div>
            <label htmlFor="openings" className={labelClass}>
              Openings
            </label>
            <input
              id="openings"
              type="number"
              className={inputClass}
              {...register("openings", { min: { value: 1, message: "At least 1 opening is required." } })}
            />
            {errors.openings && <p className={errorClass}>{errors.openings.message}</p>}
          </div>

          <div>
            <label htmlFor="application_deadline" className={labelClass}>
              Application Deadline
            </label>
            <input
              id="application_deadline"
              type="date"
              className={inputClass}
              {...register("application_deadline", { required: "Deadline is required." })}
            />
            {errors.application_deadline && (
              <p className={errorClass}>{errors.application_deadline.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="salary_min" className={labelClass}>
              Salary (Min)
            </label>
            <input
              id="salary_min"
              type="number"
              className={inputClass}
              {...register("salary_min", {
                required: "Minimum salary is required.",
                min: { value: 0, message: "Salary cannot be negative." },
              })}
            />
            {errors.salary_min && <p className={errorClass}>{errors.salary_min.message}</p>}
          </div>

          <div>
            <label htmlFor="salary_max" className={labelClass}>
              Salary (Max)
            </label>
            <input
              id="salary_max"
              type="number"
              className={inputClass}
              {...register("salary_max", {
                required: "Maximum salary is required.",
                min: { value: 0, message: "Salary cannot be negative." },
              })}
            />
            {errors.salary_max && <p className={errorClass}>{errors.salary_max.message}</p>}
          </div>
        </div>
      </section>

      {/* ---- Eligibility ---- */}
      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Eligibility</h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="min_cgpa" className={labelClass}>
              Minimum CGPA
            </label>
            <input
              id="min_cgpa"
              type="number"
              step="0.01"
              className={inputClass}
              {...register("min_cgpa", {
                required: "Minimum CGPA is required.",
                min: { value: 0, message: "CGPA cannot be negative." },
                max: { value: 10, message: "CGPA cannot exceed 10." },
              })}
            />
            {errors.min_cgpa && <p className={errorClass}>{errors.min_cgpa.message}</p>}
          </div>

          <div>
            <label htmlFor="max_backlogs" className={labelClass}>
              Max Backlogs Allowed
            </label>
            <input
              id="max_backlogs"
              type="number"
              className={inputClass}
              {...register("max_backlogs", { min: { value: 0, message: "Cannot be negative." } })}
            />
            {errors.max_backlogs && <p className={errorClass}>{errors.max_backlogs.message}</p>}
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="eligible_departments" className={labelClass}>
              Eligible Departments <span className="text-gray-400">(comma-separated, blank = all)</span>
            </label>
            <input
              id="eligible_departments"
              type="text"
              placeholder="CSE, ECE, ME"
              className={inputClass}
              {...register("eligible_departments")}
            />
          </div>

          <div>
            <label htmlFor="eligible_batches" className={labelClass}>
              Eligible Batches <span className="text-gray-400">(comma-separated years)</span>
            </label>
            <input
              id="eligible_batches"
              type="text"
              placeholder="2025, 2026"
              className={inputClass}
              {...register("eligible_batches")}
            />
          </div>

          <div>
            <label htmlFor="eligible_degrees" className={labelClass}>
              Eligible Degrees <span className="text-gray-400">(comma-separated)</span>
            </label>
            <input
              id="eligible_degrees"
              type="text"
              placeholder="B.Tech, M.Tech"
              className={inputClass}
              {...register("eligible_degrees")}
            />
          </div>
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
