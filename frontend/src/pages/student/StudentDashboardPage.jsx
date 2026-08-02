import StudentDashboard from "../../components/student/StudentDashboard";

/**
 * Student dashboard page — layout/chrome comes from StudentLayout
 * (already wired in routing); this page just renders the dashboard
 * widget itself.
 */
export default function StudentDashboardPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Student Dashboard</h1>
      <StudentDashboard />
    </div>
  );
}
