import { Link } from "react-router-dom";

import RegisterForm from "../../components/forms/RegisterForm";
import { ROUTE_PATHS } from "../../utils/routePaths";

/**
 * Register page — renders the RegisterForm inside a simple centered
 * card. All registration logic (including student/company switching)
 * lives in RegisterForm; this page is just layout + a link to login.
 */
export default function RegisterPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 px-4 py-12">
      <div className="w-full max-w-md space-y-6 rounded-lg bg-white p-8 shadow-md">
        <div>
          <h1 className="text-center text-2xl font-semibold text-gray-900">
            Create your account
          </h1>
          <p className="mt-1 text-center text-sm text-gray-500">
            Campus Placement Portal
          </p>
        </div>

        <RegisterForm />

        <p className="text-center text-sm text-gray-500">
          Already have an account?{" "}
          <Link to={ROUTE_PATHS.LOGIN} className="font-medium text-indigo-600 hover:text-indigo-500">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
