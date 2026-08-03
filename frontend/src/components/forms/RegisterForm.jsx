import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import * as authService from "../../services/authService";
import { ROLES } from "../../utils/constants";
import { ROUTE_PATHS } from "../../utils/routePaths";
import Input from "../ui/Input";
import Button from "../ui/Button";
import Alert from "../ui/Alert";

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
          degree: formData.degree || "B.Tech",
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
        <Button
          type="button"
          variant={role === ROLES.STUDENT ? "primary" : "ghost"}
          className="flex-1"
          onClick={() => setRole(ROLES.STUDENT)}
        >
          Student
        </Button>
        <Button
          type="button"
          variant={role === ROLES.COMPANY ? "primary" : "ghost"}
          className="flex-1"
          onClick={() => setRole(ROLES.COMPANY)}
        >
          Company
        </Button>
      </div>

      {serverError && <Alert variant="error">{serverError}</Alert>}

      {/* ---- Shared fields ---- */}
      <Input
        id="fullName"
        type="text"
        label="Name"
        autoComplete="name"
        error={errors.fullName?.message}
        {...register("fullName", {
          required: "Name is required.",
          minLength: { value: 2, message: "Name must be at least 2 characters." },
        })}
      />

      <Input
        id="email"
        type="email"
        label="Email"
        autoComplete="email"
        error={errors.email?.message}
        {...register("email", {
          required: "Email is required.",
          pattern: { value: EMAIL_PATTERN, message: "Enter a valid email address." },
        })}
      />

      <Input
        id="password"
        type="password"
        label="Password"
        autoComplete="new-password"
        error={errors.password?.message}
        {...register("password", {
          required: "Password is required.",
          minLength: { value: 8, message: "Password must be at least 8 characters." },
          pattern: {
            value: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).+$/,
            message: "Password must contain an uppercase letter, lowercase letter, and a number.",
          },
        })}
      />

      <Input
        id="confirmPassword"
        type="password"
        label="Confirm Password"
        autoComplete="new-password"
        error={errors.confirmPassword?.message}
        {...register("confirmPassword", {
          required: "Please confirm your password.",
          validate: (value) => value === password || "Passwords do not match.",
        })}
      />

      {/* ---- Student-only fields ---- */}
      {role === ROLES.STUDENT && (
        <>
          <Input
            id="rollNumber"
            type="text"
            label="Register Number"
            error={errors.rollNumber?.message}
            {...register("rollNumber", { required: "Register number is required." })}
          />

          <Input
            id="department"
            type="text"
            label="Department"
            error={errors.department?.message}
            {...register("department", { required: "Department is required." })}
          />

          <Input
            id="batchYear"
            type="number"
            label="Batch"
            error={errors.batchYear?.message}
            {...register("batchYear", {
              required: "Batch year is required.",
              min: { value: 2000, message: "Enter a valid batch year." },
              max: { value: CURRENT_YEAR + 6, message: "Enter a valid batch year." },
            })}
          />
        </>
      )}

      {/* ---- Company-only fields ---- */}
      {role === ROLES.COMPANY && (
        <>
          <Input
            id="companyName"
            type="text"
            label="Company Name"
            error={errors.companyName?.message}
            {...register("companyName", { required: "Company name is required." })}
          />

          <Input
            id="website"
            type="text"
            label="Website"
            placeholder="https://example.com"
            error={errors.website?.message}
            {...register("website", {
              required: "Website is required.",
              pattern: { value: URL_PATTERN, message: "Enter a valid URL (https://...)." },
            })}
          />
        </>
      )}

      <Button type="submit" isLoading={isSubmitting} className="w-full">
        {isSubmitting ? "Creating account…" : "Create account"}
      </Button>
    </form>
  );
}
