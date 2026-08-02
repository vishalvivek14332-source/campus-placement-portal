import { useState } from "react";

const TABS = [
  { key: "jobs", label: "Jobs" },
  { key: "applications", label: "Applications" },
  { key: "interviews", label: "Interviews" },
];

/**
 * RecentActivityCard — tab-switched view of recent jobs, applications,
 * and interviews. Purely presentational: AdminDashboard fetches each
 * list and passes it down along with its own loading/error state.
 *
 * NOTE: the "applications" tab has no backing data — the existing
 * applicationService only exposes listMyApplications() (student-
 * scoped) and listCompanyApplications() (company-scoped); there is no
 * admin-wide applications endpoint wrapped in the service layer. That
 * tab renders the `applicationsError` message passed in rather than a
 * fabricated list.
 *
 * @param {{
 *   jobs?: object[], jobsLoading?: boolean, jobsError?: string|null,
 *   applications?: object[], applicationsLoading?: boolean, applicationsError?: string|null,
 *   interviews?: object[], interviewsLoading?: boolean, interviewsError?: string|null,
 * }} props
 */
export default function RecentActivityCard({
  jobs = [],
  jobsLoading = false,
  jobsError = null,
  applications = [],
  applicationsLoading = false,
  applicationsError = null,
  interviews = [],
  interviewsLoading = false,
  interviewsError = null,
}) {
  const [activeTab, setActiveTab] = useState("jobs");

  const tabData = {
    jobs: { items: jobs, isLoading: jobsLoading, error: jobsError, empty: "No recent job postings." },
    applications: {
      items: applications,
      isLoading: applicationsLoading,
      error: applicationsError,
      empty: "No recent applications.",
    },
    interviews: {
      items: interviews,
      isLoading: interviewsLoading,
      error: interviewsError,
      empty: "No recent interviews.",
    },
  };
  const current = tabData[activeTab];

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Recent Activity</h2>

      <div className="mt-3 flex gap-1 rounded-md border border-gray-200 p-1">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setActiveTab(tab.key)}
            className={`flex-1 rounded px-3 py-1.5 text-sm font-medium transition-colors ${
              activeTab === tab.key
                ? "bg-indigo-600 text-white"
                : "text-gray-600 hover:bg-gray-100"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="mt-4">
        {current.isLoading && (
          <div className="space-y-2">
            <div className="h-4 w-full animate-pulse rounded bg-gray-200" />
            <div className="h-4 w-5/6 animate-pulse rounded bg-gray-200" />
            <div className="h-4 w-2/3 animate-pulse rounded bg-gray-200" />
          </div>
        )}

        {!current.isLoading && current.error && (
          <p className="text-sm text-red-600">{current.error}</p>
        )}

        {!current.isLoading && !current.error && current.items.length === 0 && (
          <p className="text-sm text-gray-400">{current.empty}</p>
        )}

        {!current.isLoading && !current.error && current.items.length > 0 && (
          <ul className="divide-y divide-gray-100">
            {activeTab === "jobs" &&
              current.items.map((job) => (
                <li key={job.id} className="flex items-center justify-between py-2 text-sm">
                  <span className="text-gray-700">{job.title}</span>
                  <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-600">
                    {job.status}
                  </span>
                </li>
              ))}

            {activeTab === "applications" &&
              current.items.map((application) => (
                <li
                  key={application.id}
                  className="flex items-center justify-between py-2 text-sm"
                >
                  <span className="text-gray-700">
                    {application.job?.title ?? `Application #${application.id}`}
                  </span>
                  <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-600">
                    {application.status}
                  </span>
                </li>
              ))}

            {activeTab === "interviews" &&
              current.items.map((interview) => (
                <li
                  key={interview.id}
                  className="flex items-center justify-between py-2 text-sm"
                >
                  <span className="text-gray-700">
                    {interview.job?.title ?? `Interview #${interview.id}`}
                  </span>
                  <span className="text-xs text-gray-500">
                    {interview.scheduled_at
                      ? new Date(interview.scheduled_at).toLocaleString()
                      : "—"}
                  </span>
                </li>
              ))}
          </ul>
        )}
      </div>
    </section>
  );
}
