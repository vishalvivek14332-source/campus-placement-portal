import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import { ROUTE_PATHS } from "../../utils/routePaths";

const ROLE_REDIRECTS = {
  [ROLES.ADMIN]: ROUTE_PATHS.ADMIN_DASHBOARD,
  [ROLES.STUDENT]: ROUTE_PATHS.STUDENT_DASHBOARD,
  [ROLES.COMPANY]: ROUTE_PATHS.COMPANY_DASHBOARD,
};

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * LoginForm — email/password login for all three roles.
 *
 * Tries the standard student/company login endpoint first; if that
 * rejects the credentials, falls back to the admin login endpoint with
 * the same credentials, so a single form can serve every role without
 * asking the user which portal they belong to.
 *
 * On success, redirects based on the returned user's role.
 */
export default function LoginForm() {
  const { login, loginAdmin } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ mode: "onBlur" });

  const onSubmit = async (formData) => {
    setServerError(null);
    const credentials = { email: formData.email, password: formData.password };

    let payload;
    try {
      payload = await login(credentials);
    } catch (studentOrCompanyError) {
      try {
        payload = await loginAdmin(credentials);
      } catch (adminError) {
        setServerError(
          extractErrorMessage(adminError, "Invalid email or password. Please try again.")
        );
        return;
      }
    }

    const role = payload?.user?.role;
    navigate(ROLE_REDIRECTS[role] ?? ROUTE_PATHS.HOME, { replace: true });
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
      {serverError && (
        <div className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
          {serverError}
        </div>
      )}

      <div>
        <label htmlFor="email" className="block text-sm font-medium text-gray-700">
          Email
        </label>
        <input
          id="email"
          type="email"
          autoComplete="email"
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm
                     shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1
                     focus:ring-indigo-500"
          {...register("email", {
            required: "Email is required.",
            pattern: { value: EMAIL_PATTERN, message: "Enter a valid email address." },
          })}
        />
        {errors.email && (
          <p className="mt-1 text-sm text-red-600">{errors.email.message}</p>
        )}
      </div>

      <div>
        <label htmlFor="password" className="block text-sm font-medium text-gray-700">
          Password
        </label>
        <input
          id="password"
          type="password"
          autoComplete="current-password"
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm
                     shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1
                     focus:ring-indigo-500"
          {...register("password", {
            required: "Password is required.",
            minLength: { value: 6, message: "Password must be at least 6 characters." },
          })}
        />
        {errors.password && (
          <p className="mt-1 text-sm text-red-600">{errors.password.message}</p>
        )}
      </div>

      <button
        type="submit"
        disabled={isSubmitting}
        className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white
                   shadow-sm hover:bg-indigo-500 focus:outline-none focus:ring-2
                   focus:ring-indigo-500 focus:ring-offset-2 disabled:cursor-not-allowed
                   disabled:opacity-60"
      >
        {isSubmitting ? "Signing in…" : "Sign in"}
      </button>
    </form>
  );
}
