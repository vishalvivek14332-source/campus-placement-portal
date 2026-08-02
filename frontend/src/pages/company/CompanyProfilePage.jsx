import CompanyProfileForm from "../../components/company/CompanyProfileForm";

/**
 * Company profile page — layout/chrome comes from CompanyLayout
 * (already wired in routing); this page just renders the profile
 * form itself.
 */
export default function CompanyProfilePage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Company Profile</h1>
      <CompanyProfileForm />
    </div>
  );
}
