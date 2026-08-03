import Card from "../ui/Card";
import Input from "../ui/Input";

/**
 * AcademicInfoCard — editable "Academic Details" section.
 *
 * A reusable react-hook-form fieldset, meant to be rendered inside a
 * parent <form> (StudentProfileForm) that owns the useForm() instance.
 * Receives `register`/`errors` from the parent rather than creating
 * its own form context.
 *
 * NOTE: field names (roll_number, department, degree, batch_year,
 * cgpa, backlogs) mirror the Student model as best known; adjust if
 * the backend's actual student schema field names differ.
 */
export default function AcademicInfoCard({ register, errors = {} }) {
  return (
    <Card title="Academic Details" subtitle="Your registration number, department, and academic performance.">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Input
          id="roll_number"
          type="text"
          label="Register Number"
          error={errors.roll_number?.message}
          {...register("roll_number", { required: "Register number is required." })}
        />

        <Input
          id="department"
          type="text"
          label="Department"
          error={errors.department?.message}
          {...register("department", { required: "Department is required." })}
        />

        <Input
          id="degree"
          type="text"
          label="Degree"
          placeholder="e.g. B.Tech"
          error={errors.degree?.message}
          {...register("degree", { required: "Degree is required." })}
        />

        <Input
          id="batch_year"
          type="number"
          label="Batch"
          error={errors.batch_year?.message}
          {...register("batch_year", {
            required: "Batch year is required.",
            min: { value: 2000, message: "Enter a valid batch year." },
          })}
        />

        <Input
          id="cgpa"
          type="number"
          step="0.01"
          label="CGPA"
          error={errors.cgpa?.message}
          {...register("cgpa", {
            required: "CGPA is required.",
            min: { value: 0, message: "CGPA cannot be negative." },
            max: { value: 10, message: "CGPA cannot exceed 10." },
          })}
        />

        <Input
          id="backlogs"
          type="number"
          label="Backlogs"
          error={errors.backlogs?.message}
          {...register("backlogs", { min: { value: 0, message: "Backlogs cannot be negative." } })}
        />
      </div>
    </Card>
  );
}
