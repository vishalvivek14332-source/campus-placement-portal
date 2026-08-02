import { useEffect, useState } from "react";

import * as companyService from "../../services/companyService";
import * as interviewService from "../../services/interviewService";
import * as notificationService from "../../services/notificationService";
import CompanyInfoCard from "./CompanyInfoCard";
import CompanyStatisticsCard from "./CompanyStatisticsCard";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

const cardClass = "rounded-lg border border-gray-200 bg-white p-5 shadow-sm";

function SkeletonCard({ title }) {
  return (
    <section className={cardClass}>
      <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
      <div className="mt-3 space-y-2">
        <div className="h-4 w-3/4 animate-pulse rounded bg-gray-200" />
        <div className="h-4 w-1/2 animate-pulse rounded bg-gray-200" />
      </div>
    </section>
  );
}

function SectionCard({ title, isLoading, error, isEmpty, emptyMessage, children }) {
  if (isLoading) return <SkeletonCard title={title} />;

  return (
    <section className={cardClass}>
      <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
      <div className="mt-3">
        {error && <p className="text-sm text-red-600">{error}</p>}
        {!error && isEmpty && <p className="text-sm text-gray-400">{emptyMessage}</p>}
        {!error && !isEmpty && children}
      </div>
    </section>
  );
}

/**
 * CompanyDashboard — company profile summary, key stats (active/closed
 * jobs, total applicants, upcoming interviews, verification status),
 * and recent-activity previews (upcoming interviews / notifications).
 *
 * Each data source is fetched independently with its own
 * loading/error state (rendered as a skeleton while pending) so one
 * failing request doesn't blank the rest of the dashboard.
 *
 * NOTE: field names read off companyService.getDashboard() (active_
 * jobs_count, closed_jobs_count, total_applicants, is_verified, plus
 * a nested `company` profile object) mirror the backend's dashboard
 * endpoint as best known; adjust if the actual response shape differs.
 */
export default function CompanyDashboard() {
  const [dashboard, setDashboard] = useState(null);
  const [dashboardState, setDashboardState] = useState({ isLoading: true, error: null });

  const [interviews, setInterviews] = useState([]);
  const [interviewsState, setInterviewsState] = useState({ isLoading: true, error: null });

  const [notifications, setNotifications] = useState([]);
  const [notificationsState, setNotificationsState] = useState({ isLoading: true, error: null });

  useEffect(() => {
    let cancelled = false;

    companyService
      .getDashboard()
      .then(({ data }) => {
        if (!cancelled) setDashboard(data?.data ?? null);
      })
      .catch((err) => {
        if (!cancelled) {
          setDashboardState({
            isLoading: false,
            error: extractErrorMessage(err, "Failed to load dashboard data."),
          });
        }
      })
      .finally(() => {
        if (!cancelled) setDashboardState((s) => ({ ...s, isLoading: false }));
      });

    interviewService
      .listCompanyInterviews({ page: 1, per_page: 5, sort_by: "upcoming" })
      .then(({ data }) => {
        if (!cancelled) setInterviews(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setInterviewsState({
            isLoading: false,
            error: extractErrorMessage(err, "Failed to load upcoming interviews."),
          });
        }
      })
      .finally(() => {
        if (!cancelled) setInterviewsState((s) => ({ ...s, isLoading: false }));
      });

    notificationService
      .listMyNotifications({ page: 1, per_page: 5, sort_by: "newest" })
      .then(({ data }) => {
        if (!cancelled) setNotifications(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setNotificationsState({
            isLoading: false,
            error: extractErrorMessage(err, "Failed to load recent notifications."),
          });
        }
      })
      .finally(() => {
        if (!cancelled) setNotificationsState((s) => ({ ...s, isLoading: false }));
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const company = dashboard?.company ?? dashboard?.profile ?? null;

  return (
    <div className="space-y-6">
      {/* ---- Company profile summary ---- */}
      {dashboardState.isLoading && <SkeletonCard title="Company Profile" />}
      {!dashboardState.isLoading && dashboardState.error && (
        <section className={cardClass}>
          <h2 className="text-lg font-semibold text-gray-900">Company Profile</h2>
          <p className="mt-2 text-sm text-red-600">{dashboardState.error}</p>
        </section>
      )}
      {!dashboardState.isLoading && !dashboardState.error && company && (
        <CompanyInfoCard company={company} />
      )}

      {/* ---- Statistics ---- */}
      <CompanyStatisticsCard
        isLoading={dashboardState.isLoading}
        activeJobs={dashboard?.active_jobs_count ?? 0}
        closedJobs={dashboard?.closed_jobs_count ?? 0}
        totalApplicants={dashboard?.total_applicants ?? 0}
        upcomingInterviews={interviews.length}
        isVerified={company?.is_verified ?? dashboard?.is_verified ?? false}
      />

      {/* ---- Upcoming interviews ---- */}
      <SectionCard
        title="Upcoming Interviews"
        isLoading={interviewsState.isLoading}
        error={interviewsState.error}
        isEmpty={interviews.length === 0}
        emptyMessage="No upcoming interviews scheduled."
      >
        <ul className="divide-y divide-gray-100">
          {interviews.map((interview) => (
            <li key={interview.id} className="flex items-center justify-between py-2 text-sm">
              <span className="text-gray-700">
                {interview.job?.title ?? `Interview #${interview.id}`} —{" "}
                {interview.student?.roll_number ?? "Candidate"}
              </span>
              <span className="text-xs text-gray-500">
                {interview.scheduled_at
                  ? new Date(interview.scheduled_at).toLocaleString()
                  : "—"}
              </span>
            </li>
          ))}
        </ul>
      </SectionCard>

      {/* ---- Recent notifications ---- */}
      <SectionCard
        title="Recent Notifications"
        isLoading={notificationsState.isLoading}
        error={notificationsState.error}
        isEmpty={notifications.length === 0}
        emptyMessage="No notifications yet."
      >
        <ul className="divide-y divide-gray-100">
          {notifications.map((notification) => (
            <li key={notification.id} className="py-2 text-sm">
              <p className={notification.is_read ? "text-gray-600" : "font-medium text-gray-900"}>
                {notification.title}
              </p>
              <p className="text-xs text-gray-500">{notification.message}</p>
            </li>
          ))}
        </ul>
      </SectionCard>
    </div>
  );
}
