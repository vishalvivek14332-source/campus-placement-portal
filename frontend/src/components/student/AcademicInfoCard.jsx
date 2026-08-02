const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";
const errorClass = "mt-1 text-sm text-red-600";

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
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Academic Details</h2>
      <p className="mt-1 text-sm text-gray-500">
        Your registration number, department, and academic performance.
      </p>

      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="roll_number" className={labelClass}>
            Register Number
          </label>
          <input
            id="roll_number"
            type="text"
            className={inputClass}
            {...register("roll_number", { required: "Register number is required." })}
          />
          {errors.roll_number && <p className={errorClass}>{errors.roll_number.message}</p>}
        </div>

        <div>
          <label htmlFor="department" className={labelClass}>
            Department
          </label>
          <input
            id="department"
            type="text"
            className={inputClass}
            {...register("department", { required: "Department is required." })}
          />
          {errors.department && <p className={errorClass}>{errors.department.message}</p>}
        </div>

        <div>
          <label htmlFor="degree" className={labelClass}>
            Degree
          </label>
          <input
            id="degree"
            type="text"
            placeholder="e.g. B.Tech"
            className={inputClass}
            {...register("degree", { required: "Degree is required." })}
          />
          {errors.degree && <p className={errorClass}>{errors.degree.message}</p>}
        </div>

        <div>
          <label htmlFor="batch_year" className={labelClass}>
            Batch
          </label>
          <input
            id="batch_year"
            type="number"
            className={inputClass}
            {...register("batch_year", {
              required: "Batch year is required.",
              min: { value: 2000, message: "Enter a valid batch year." },
            })}
          />
          {errors.batch_year && <p className={errorClass}>{errors.batch_year.message}</p>}
        </div>

        <div>
          <label htmlFor="cgpa" className={labelClass}>
            CGPA
          </label>
          <input
            id="cgpa"
            type="number"
            step="0.01"
            className={inputClass}
            {...register("cgpa", {
              required: "CGPA is required.",
              min: { value: 0, message: "CGPA cannot be negative." },
              max: { value: 10, message: "CGPA cannot exceed 10." },
            })}
          />
          {errors.cgpa && <p className={errorClass}>{errors.cgpa.message}</p>}
        </div>

        <div>
          <label htmlFor="backlogs" className={labelClass}>
            Backlogs
          </label>
          <input
            id="backlogs"
            type="number"
            className={inputClass}
            {...register("backlogs", {
              min: { value: 0, message: "Backlogs cannot be negative." },
            })}
          />
          {errors.backlogs && <p className={errorClass}>{errors.backlogs.message}</p>}
        </div>
      </div>
    </section>
  );
}
