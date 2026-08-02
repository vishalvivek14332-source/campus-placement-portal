import CompanyDashboard from "../../components/company/CompanyDashboard";

/**
 * Company dashboard page.
 */
export default function CompanyDashboardPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Company Dashboard</h1>
      <CompanyDashboard />
    </div>
  );
}
