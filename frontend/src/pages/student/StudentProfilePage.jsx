import StudentProfileForm from "../../components/student/StudentProfileForm";

/**
 * Student profile page.
 */
export default function StudentProfilePage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Student Profile</h1>
      <StudentProfileForm />
    </div>
  );
}
