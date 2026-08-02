import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import * as authService from "../../services/authService";
import { ROLES } from "../../utils/constants";
import { ROUTE_PATHS } from "../../utils/routePaths";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const URL_PATTERN = /^https?:\/\/.+\..+/;
const CURRENT_YEAR = new Date().getFullYear();

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/** Splits a single "Full Name" input into the first_name/last_name the backend expects. */
function splitFullName(fullName) {
  const trimmed = fullName.trim().replace(/\s+/g, " ");
  const [firstName, ...rest] = trimmed.split(" ");
  return { firstName, lastName: rest.length ? rest.join(" ") : firstName };
}

const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";
const errorClass = "mt-1 text-sm text-red-600";

/**
 * RegisterForm — student/company registration with dynamic form
 * switching for the role-specific fields.
 *
 * Shared fields: Name, Email, Password, Confirm Password.
 * Student adds:  Register Number, Department, Batch.
 * Company adds:  Company Name, Website.
 *
 * On success, redirects to /login (registration does not auto sign
 * the user in — AuthContext exposes no register* methods).
 */
export default function RegisterForm() {
  const navigate = useNavigate();
  const [role, setRole] = useState(ROLES.STUDENT);
  const [serverError, setServerError] = useState(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm({ mode: "onBlur" });

  const password = watch("password");

  const onSubmit = async (formData) => {
    setServerError(null);
    const { firstName, lastName } = splitFullName(formData.fullName);

    try {
      if (role === ROLES.STUDENT) {
        await authService.registerStudent({
          first_name: firstName,
          last_name: lastName,
          email: formData.email,
          password: formData.password,
          roll_number: formData.rollNumber,
          department: formData.department,
          batch_year: Number(formData.batchYear),
        });
      } else {
        await authService.registerCompany({
          first_name: firstName,
          last_name: lastName,
          email: formData.email,
          password: formData.password,
          company_name: formData.companyName,
          website: formData.website,
        });
      }

      navigate(ROUTE_PATHS.LOGIN, { replace: true, state: { registered: true } });
    } catch (err) {
      setServerError(extractErrorMessage(err, "Registration failed. Please try again."));
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
      {/* ---- Role switcher ---- */}
      <div className="flex rounded-md border border-gray-300 p-1">
        <button
          type="button"
          onClick={() => setRole(ROLES.STUDENT)}
          className={`flex-1 rounded px-3 py-1.5 text-sm font-medium transition-colors ${
            role === ROLES.STUDENT
              ? "bg-indigo-600 text-white"
              : "text-gray-600 hover:bg-gray-100"
          }`}
        >
          Student
        </button>
        <button
          type="button"
          onClick={() => setRole(ROLES.COMPANY)}
          className={`flex-1 rounded px-3 py-1.5 text-sm font-medium transition-colors ${
            role === ROLES.COMPANY
              ? "bg-indigo-600 text-white"
              : "text-gray-600 hover:bg-gray-100"
          }`}
        >
          Company
        </button>
      </div>

      {serverError && (
        <div className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
          {serverError}
        </div>
      )}

      {/* ---- Shared fields ---- */}
      <div>
        <label htmlFor="fullName" className={labelClass}>
          Name
        </label>
        <input
          id="fullName"
          type="text"
          autoComplete="name"
          className={inputClass}
          {...register("fullName", {
            required: "Name is required.",
            minLength: { value: 2, message: "Name must be at least 2 characters." },
          })}
        />
        {errors.fullName && <p className={errorClass}>{errors.fullName.message}</p>}
      </div>

      <div>
        <label htmlFor="email" className={labelClass}>
          Email
        </label>
        <input
          id="email"
          type="email"
          autoComplete="email"
          className={inputClass}
          {...register("email", {
            required: "Email is required.",
            pattern: { value: EMAIL_PATTERN, message: "Enter a valid email address." },
          })}
        />
        {errors.email && <p className={errorClass}>{errors.email.message}</p>}
      </div>

      <div>
        <label htmlFor="password" className={labelClass}>
          Password
        </label>
        <input
          id="password"
          type="password"
          autoComplete="new-password"
          className={inputClass}
          {...register("password", {
            required: "Password is required.",
            minLength: { value: 8, message: "Password must be at least 8 characters." },
          })}
        />
        {errors.password && <p className={errorClass}>{errors.password.message}</p>}
      </div>

      <div>
        <label htmlFor="confirmPassword" className={labelClass}>
          Confirm Password
        </label>
        <input
          id="confirmPassword"
          type="password"
          autoComplete="new-password"
          className={inputClass}
          {...register("confirmPassword", {
            required: "Please confirm your password.",
            validate: (value) => value === password || "Passwords do not match.",
          })}
        />
        {errors.confirmPassword && (
          <p className={errorClass}>{errors.confirmPassword.message}</p>
        )}
      </div>

      {/* ---- Student-only fields ---- */}
      {role === ROLES.STUDENT && (
        <>
          <div>
            <label htmlFor="rollNumber" className={labelClass}>
              Register Number
            </label>
            <input
              id="rollNumber"
              type="text"
              className={inputClass}
              {...register("rollNumber", {
                required: "Register number is required.",
              })}
            />
            {errors.rollNumber && <p className={errorClass}>{errors.rollNumber.message}</p>}
          </div>

          <div>
            <label htmlFor="department" className={labelClass}>
              Department
            </label>
            <input
              id="department"
              type="text"
              className={inputClass}
              {...register("department", {
                required: "Department is required.",
              })}
            />
            {errors.department && <p className={errorClass}>{errors.department.message}</p>}
          </div>

          <div>
            <label htmlFor="batchYear" className={labelClass}>
              Batch
            </label>
            <input
              id="batchYear"
              type="number"
              className={inputClass}
              {...register("batchYear", {
                required: "Batch year is required.",
                min: { value: 2000, message: "Enter a valid batch year." },
                max: { value: CURRENT_YEAR + 6, message: "Enter a valid batch year." },
              })}
            />
            {errors.batchYear && <p className={errorClass}>{errors.batchYear.message}</p>}
          </div>
        </>
      )}

      {/* ---- Company-only fields ---- */}
      {role === ROLES.COMPANY && (
        <>
          <div>
            <label htmlFor="companyName" className={labelClass}>
              Company Name
            </label>
            <input
              id="companyName"
              type="text"
              className={inputClass}
              {...register("companyName", {
                required: "Company name is required.",
              })}
            />
            {errors.companyName && <p className={errorClass}>{errors.companyName.message}</p>}
          </div>

          <div>
            <label htmlFor="website" className={labelClass}>
              Website
            </label>
            <input
              id="website"
              type="text"
              placeholder="https://example.com"
              className={inputClass}
              {...register("website", {
                required: "Website is required.",
                pattern: { value: URL_PATTERN, message: "Enter a valid URL (https://...)." },
              })}
            />
            {errors.website && <p className={errorClass}>{errors.website.message}</p>}
          </div>
        </>
      )}

      <button
        type="submit"
        disabled={isSubmitting}
        className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white
                   shadow-sm hover:bg-indigo-500 focus:outline-none focus:ring-2
                   focus:ring-indigo-500 focus:ring-offset-2 disabled:cursor-not-allowed
                   disabled:opacity-60"
      >
        {isSubmitting ? "Creating account…" : "Create account"}
      </button>
    </form>
  );
}
