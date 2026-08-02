import { useEffect, useState } from "react";

import { useAuth } from "../../hooks/useAuth";
import * as studentService from "../../services/studentService";
import * as companyService from "../../services/companyService";
import * as jobService from "../../services/jobService";
import * as interviewService from "../../services/interviewService";
import * as notificationService from "../../services/notificationService";

import StatisticsCard from "./StatisticsCard";
import SystemOverviewCard from "./SystemOverviewCard";
import VerificationQueueCard from "./VerificationQueueCard";
import RecentActivityCard from "./RecentActivityCard";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

const emptyState = { isLoading: true, error: null };

/**
 * AdminDashboard — platform-wide overview.
 *
 * Fetches every section independently (own loading/error state) so one
 * failing request doesn't blank the rest of the dashboard, using only
 * the service functions that already exist:
 *
 *   studentService.listStudents()        -> total students
 *   companyService.listCompanies()       -> total / verified / pending
 *                                            companies, verification queue
 *   jobService.listJobs()                -> active jobs, recent jobs
 *   interviewService.searchInterviews()  -> scheduled interviews, recent
 *                                            interviews (admin-only route)
 *   notificationService.searchNotifications() -> recent notifications
 *                                                 (admin-only route)
 *
 * "Total Applications" / "Recent Applications" cannot be sourced from
 * the current service layer: applicationService only exposes
 * listMyApplications() (student-scoped) and listCompanyApplications()
 * (company-scoped) — there is no admin-wide applications endpoint
 * wrapped. Those slots render an explicit "not available" state
 * instead of fabricated data.
 *
 * NOTE: filter/param names used below (is_verified, status) are best
 * guesses at each list endpoint's query contract; adjust if the
 * backend's actual filters differ.
 */
export default function AdminDashboard() {
  const { user } = useAuth();

  const [totalStudents, setTotalStudents] = useState(0);
  const [studentsState, setStudentsState] = useState(emptyState);

  const [totalCompanies, setTotalCompanies] = useState(0);
  const [verifiedCompanies, setVerifiedCompanies] = useState(0);
  const [pendingCompanies, setPendingCompanies] = useState([]);
  const [companiesState, setCompaniesState] = useState(emptyState);

  const [activeJobsCount, setActiveJobsCount] = useState(0);
  const [recentJobs, setRecentJobs] = useState([]);
  const [jobsState, setJobsState] = useState(emptyState);

  const [scheduledInterviewsCount, setScheduledInterviewsCount] = useState(0);
  const [recentInterviews, setRecentInterviews] = useState([]);
  const [interviewsState, setInterviewsState] = useState(emptyState);

  const [recentNotifications, setRecentNotifications] = useState([]);
  const [notificationsState, setNotificationsState] = useState(emptyState);

  // No admin-wide applications endpoint exists in applicationService —
  // this section is permanently "unavailable" rather than fetched.
  const applicationsUnavailableMessage =
    "Application data is not available: the current service layer has no admin-wide applications endpoint.";

  useEffect(() => {
    let cancelled = false;

    studentService
      .listStudents({ page: 1, per_page: 1 })
      .then(({ data }) => {
        if (!cancelled) setTotalStudents(data?.data?.total ?? 0);
      })
      .catch((err) => {
        if (!cancelled) {
          setStudentsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load student totals.") });
        }
      })
      .finally(() => {
        if (!cancelled) setStudentsState((s) => ({ ...s, isLoading: false }));
      });

    Promise.all([
      companyService.listCompanies({ page: 1, per_page: 1, is_verified: true }),
      companyService.listCompanies({ page: 1, per_page: 5, is_verified: false, sort_by: "newest" }),
    ])
      .then(([verifiedRes, pendingRes]) => {
        if (cancelled) return;
        const verifiedTotal = verifiedRes?.data?.data?.total ?? 0;
        const pendingItems = pendingRes?.data?.data?.items ?? [];
        const pendingTotal = pendingRes?.data?.data?.total ?? pendingItems.length;
        setVerifiedCompanies(verifiedTotal);
        setPendingCompanies(pendingItems);
        setTotalCompanies(verifiedTotal + pendingTotal);
      })
      .catch((err) => {
        if (!cancelled) {
          setCompaniesState({ isLoading: false, error: extractErrorMessage(err, "Failed to load company data.") });
        }
      })
      .finally(() => {
        if (!cancelled) setCompaniesState((s) => ({ ...s, isLoading: false }));
      });

    Promise.all([
      jobService.listJobs({ page: 1, per_page: 1, status: "open" }),
      jobService.listJobs({ page: 1, per_page: 5, sort_by: "newest" }),
    ])
      .then(([activeRes, recentRes]) => {
        if (cancelled) return;
        setActiveJobsCount(activeRes?.data?.data?.total ?? 0);
        setRecentJobs(recentRes?.data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setJobsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load job data.") });
        }
      })
      .finally(() => {
        if (!cancelled) setJobsState((s) => ({ ...s, isLoading: false }));
      });

    Promise.all([
      interviewService.searchInterviews({ page: 1, per_page: 1, status: "scheduled" }),
      interviewService.searchInterviews({ page: 1, per_page: 5, sort_by: "newest" }),
    ])
      .then(([scheduledRes, recentRes]) => {
        if (cancelled) return;
        setScheduledInterviewsCount(scheduledRes?.data?.data?.total ?? 0);
        setRecentInterviews(recentRes?.data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setInterviewsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load interview data.") });
        }
      })
      .finally(() => {
        if (!cancelled) setInterviewsState((s) => ({ ...s, isLoading: false }));
      });

    notificationService
      .searchNotifications({ page: 1, per_page: 5, sort_by: "newest" })
      .then(({ data }) => {
        if (!cancelled) setRecentNotifications(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setNotificationsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load notifications.") });
        }
      })
      .finally(() => {
        if (!cancelled) setNotificationsState((s) => ({ ...s, isLoading: false }));
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-6">
      {user && (
        <p className="text-sm text-gray-500">
          Welcome back, {user.first_name ?? "Admin"}.
        </p>
      )}

      {/* ---- Top-level stat tiles ---- */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatisticsCard
          title="Total Students"
          icon="🎓"
          value={totalStudents}
          isLoading={studentsState.isLoading}
          error={studentsState.error}
        />
        <StatisticsCard
          title="Total Companies"
          icon="🏢"
          value={totalCompanies}
          isLoading={companiesState.isLoading}
          error={companiesState.error}
        />
        <StatisticsCard
          title="Verified Companies"
          icon="✅"
          value={verifiedCompanies}
          isLoading={companiesState.isLoading}
          error={companiesState.error}
        />
        <StatisticsCard
          title="Pending Verifications"
          icon="⏳"
          value={pendingCompanies.length}
          isLoading={companiesState.isLoading}
          error={companiesState.error}
        />
        <StatisticsCard
          title="Active Jobs"
          icon="💼"
          value={activeJobsCount}
          isLoading={jobsState.isLoading}
          error={jobsState.error}
        />
        <StatisticsCard
          title="Total Applications"
          icon="📄"
          error={applicationsUnavailableMessage}
        />
        <StatisticsCard
          title="Scheduled Interviews"
          icon="🗓️"
          value={scheduledInterviewsCount}
          isLoading={interviewsState.isLoading}
          error={interviewsState.error}
        />
        <StatisticsCard
          title="Recent Notifications"
          icon="🔔"
          value={recentNotifications.length}
          isLoading={notificationsState.isLoading}
          error={notificationsState.error}
        />
      </div>

      {/* ---- System overview ---- */}
      <SystemOverviewCard
        totalStudents={totalStudents}
        totalCompanies={totalCompanies}
        verifiedCompanies={verifiedCompanies}
        activeJobs={activeJobsCount}
        scheduledInterviews={scheduledInterviewsCount}
        isLoading={studentsState.isLoading || companiesState.isLoading || jobsState.isLoading || interviewsState.isLoading}
        error={studentsState.error || companiesState.error}
      />

      {/* ---- Verification queue ---- */}
      <VerificationQueueCard
        companies={pendingCompanies}
        isLoading={companiesState.isLoading}
        error={companiesState.error}
      />

      {/* ---- Recent activity (jobs / applications / interviews) ---- */}
      <RecentActivityCard
        jobs={recentJobs}
        jobsLoading={jobsState.isLoading}
        jobsError={jobsState.error}
        applications={[]}
        applicationsLoading={false}
        applicationsError={applicationsUnavailableMessage}
        interviews={recentInterviews}
        interviewsLoading={interviewsState.isLoading}
        interviewsError={interviewsState.error}
      />
    </div>
  );
}
