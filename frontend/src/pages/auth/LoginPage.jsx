import { Link } from "react-router-dom";

import LoginForm from "../../components/forms/LoginForm";
import { ROUTE_PATHS } from "../../utils/routePaths";

/**
 * Login page — renders the LoginForm inside a simple centered card.
 * All auth logic lives in LoginForm / AuthContext; this page is just
 * layout + a link to registration.
 */
export default function LoginPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 px-4">
      <div className="w-full max-w-md space-y-6 rounded-lg bg-white p-8 shadow-md">
        <div>
          <h1 className="text-center text-2xl font-semibold text-gray-900">
            Sign in to your account
          </h1>
          <p className="mt-1 text-center text-sm text-gray-500">
            Campus Placement Portal
          </p>
        </div>

        <LoginForm />

        <p className="text-center text-sm text-gray-500">
          Don&apos;t have an account?{" "}
          <Link to={ROUTE_PATHS.REGISTER} className="font-medium text-indigo-600 hover:text-indigo-500">
            Register
          </Link>
        </p>
      </div>
    </div>
  );
}
