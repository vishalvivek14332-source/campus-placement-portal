import AdminDashboard from "../../components/admin/AdminDashboard";

/**
 * Admin dashboard page — layout/chrome comes from AdminLayout
 * (already wired in routing); this page just renders the dashboard
 * widget itself.
 */
export default function Dashboard() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Admin Dashboard</h1>
      <AdminDashboard />
    </div>
  );
}
