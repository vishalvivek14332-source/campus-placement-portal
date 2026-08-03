import { useForm } from "react-hook-form";

import Card from "../ui/Card";
import Input from "../ui/Input";
import Select from "../ui/Select";
import Textarea from "../ui/Textarea";
import Button from "../ui/Button";
import Alert from "../ui/Alert";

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
      {serverError && <Alert variant="error">{serverError}</Alert>}

      {/* ---- Basic details ---- */}
      <Card title="Job Details">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <Input
              id="title"
              type="text"
              label="Title"
              error={errors.title?.message}
              {...register("title", { required: "Title is required." })}
            />
          </div>

          <div className="sm:col-span-2">
            <Textarea
              id="description"
              label="Description"
              rows={5}
              error={errors.description?.message}
              {...register("description", { required: "Description is required." })}
            />
          </div>

          <div className="sm:col-span-2">
            <Textarea id="requirements" label="Requirements" rows={3} {...register("requirements")} />
          </div>

          <Input
            id="location"
            type="text"
            label="Location"
            error={errors.location?.message}
            {...register("location", { required: "Location is required." })}
          />

          <Select
            id="job_type"
            label="Job Type"
            error={errors.job_type?.message}
            {...register("job_type", { required: "Job type is required." })}
          >
            {JOB_TYPES.map((type) => (
              <option key={type} value={type}>
                {type.replace("_", " ")}
              </option>
            ))}
          </Select>

          <Select
            id="status"
            label="Status"
            error={errors.status?.message}
            {...register("status", { required: "Status is required." })}
          >
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {status === "open" ? "Open" : "Closed"}
              </option>
            ))}
          </Select>

          <Input
            id="openings"
            type="number"
            label="Openings"
            error={errors.openings?.message}
            {...register("openings", { min: { value: 1, message: "At least 1 opening is required." } })}
          />

          <Input
            id="application_deadline"
            type="date"
            label="Application Deadline"
            error={errors.application_deadline?.message}
            {...register("application_deadline", { required: "Deadline is required." })}
          />

          <Input
            id="salary_min"
            type="number"
            label="Salary (Min)"
            error={errors.salary_min?.message}
            {...register("salary_min", {
              required: "Minimum salary is required.",
              min: { value: 0, message: "Salary cannot be negative." },
            })}
          />

          <Input
            id="salary_max"
            type="number"
            label="Salary (Max)"
            error={errors.salary_max?.message}
            {...register("salary_max", {
              required: "Maximum salary is required.",
              min: { value: 0, message: "Salary cannot be negative." },
            })}
          />
        </div>
      </Card>

      {/* ---- Eligibility ---- */}
      <Card title="Eligibility">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Input
            id="min_cgpa"
            type="number"
            step="0.01"
            label="Minimum CGPA"
            error={errors.min_cgpa?.message}
            {...register("min_cgpa", {
              required: "Minimum CGPA is required.",
              min: { value: 0, message: "CGPA cannot be negative." },
              max: { value: 10, message: "CGPA cannot exceed 10." },
            })}
          />

          <Input
            id="max_backlogs"
            type="number"
            label="Max Backlogs Allowed"
            error={errors.max_backlogs?.message}
            {...register("max_backlogs", { min: { value: 0, message: "Cannot be negative." } })}
          />

          <div className="sm:col-span-2">
            <Input
              id="eligible_departments"
              type="text"
              label="Eligible Departments"
              helperText="Comma-separated, blank = all."
              placeholder="CSE, ECE, ME"
              {...register("eligible_departments")}
            />
          </div>

          <Input
            id="eligible_batches"
            type="text"
            label="Eligible Batches"
            helperText="Comma-separated years."
            placeholder="2025, 2026"
            {...register("eligible_batches")}
          />

          <Input
            id="eligible_degrees"
            type="text"
            label="Eligible Degrees"
            helperText="Comma-separated."
            placeholder="B.Tech, M.Tech"
            {...register("eligible_degrees")}
          />
        </div>
      </Card>

      <Button type="submit" isLoading={isSubmitting}>
        {isSubmitting ? "Saving…" : submitLabel}
      </Button>
    </form>
  );
}
