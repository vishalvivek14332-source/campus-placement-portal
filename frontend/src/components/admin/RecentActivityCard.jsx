import { useState } from "react";

import Card from "../ui/Card";
import Button from "../ui/Button";
import Badge from "../ui/Badge";
import Skeleton from "../ui/Skeleton";
import Alert from "../ui/Alert";
import EmptyState from "../ui/EmptyState";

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
    <Card title="Recent Activity">
      <div className="flex gap-1 rounded-md border border-gray-200 p-1">
        {TABS.map((tab) => (
          <Button
            key={tab.key}
            type="button"
            variant={activeTab === tab.key ? "primary" : "ghost"}
            size="sm"
            className="flex-1"
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </Button>
        ))}
      </div>

      <div className="mt-4">
        {current.isLoading && <Skeleton variant="text" lines={3} />}

        {!current.isLoading && current.error && <Alert variant="error">{current.error}</Alert>}

        {!current.isLoading && !current.error && current.items.length === 0 && (
          <EmptyState title={current.empty} />
        )}

        {!current.isLoading && !current.error && current.items.length > 0 && (
          <ul className="divide-y divide-gray-100">
            {activeTab === "jobs" &&
              current.items.map((job) => (
                <li key={job.id} className="flex items-center justify-between py-2 text-sm">
                  <span className="text-gray-700">{job.title}</span>
                  <Badge variant="secondary">{job.status}</Badge>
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
                  <Badge variant="secondary">{application.status}</Badge>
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
    </Card>
  );
}
