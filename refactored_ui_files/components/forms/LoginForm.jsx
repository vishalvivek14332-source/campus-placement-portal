import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import { ROUTE_PATHS } from "../../utils/routePaths";
import Input from "../ui/Input";
import Button from "../ui/Button";
import Alert from "../ui/Alert";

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
      {serverError && <Alert variant="error">{serverError}</Alert>}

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
        autoComplete="current-password"
        error={errors.password?.message}
        {...register("password", {
          required: "Password is required.",
          minLength: { value: 6, message: "Password must be at least 6 characters." },
        })}
      />

      <Button type="submit" isLoading={isSubmitting} className="w-full">
        {isSubmitting ? "Signing in…" : "Sign in"}
      </Button>
    </form>
  );
}
