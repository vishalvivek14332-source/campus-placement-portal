import { useEffect, useState } from "react";

import { useAuth } from "../../hooks/useAuth";
import * as adminService from "../../services/adminService";
import * as studentService from "../../services/studentService";
import * as companyService from "../../services/companyService";
import * as jobService from "../../services/jobService";
import * as applicationService from "../../services/applicationService";
import * as interviewService from "../../services/interviewService";
import * as notificationService from "../../services/notificationService";

import StatisticsCard from "./StatisticsCard";
import SystemOverviewCard from "./SystemOverviewCard";
import VerificationQueueCard from "./VerificationQueueCard";
import RecentActivityCard from "./RecentActivityCard";
import ApplicationStatusBreakdownCard from "./ApplicationStatusBreakdownCard";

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
 * AdminDashboard — comprehensive platform oversight & analytics.
 */
export default function AdminDashboard() {
  const { user } = useAuth();

  // Admin stats endpoint state
  const [adminStats, setAdminStats] = useState(null);
  const [statsState, setStatsState] = useState(emptyState);

  // Lists & fallbacks
  const [pendingCompanies, setPendingCompanies] = useState([]);
  const [companiesState, setCompaniesState] = useState(emptyState);

  const [recentJobs, setRecentJobs] = useState([]);
  const [jobsState, setJobsState] = useState(emptyState);

  const [recentApplications, setRecentApplications] = useState([]);
  const [applicationsState, setApplicationsState] = useState(emptyState);

  const [recentInterviews, setRecentInterviews] = useState([]);
  const [interviewsState, setInterviewsState] = useState(emptyState);

  const [recentNotifications, setRecentNotifications] = useState([]);
  const [notificationsState, setNotificationsState] = useState(emptyState);

  const loadDashboardData = () => {
    let cancelled = false;

    // 1. Dedicated aggregated stats
    adminService
      .getAdminStats()
      .then(({ data }) => {
        if (!cancelled) setAdminStats(data?.data ?? null);
      })
      .catch((err) => {
        if (!cancelled) {
          setStatsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load platform analytics.") });
        }
      })
      .finally(() => {
        if (!cancelled) setStatsState((s) => ({ ...s, isLoading: false }));
      });

    // 2. Pending verification queue
    companyService
      .listCompanies({ page: 1, per_page: 10, is_verified: false, sort_by: "newest" })
      .then(({ data }) => {
        if (!cancelled) setPendingCompanies(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setCompaniesState({ isLoading: false, error: extractErrorMessage(err, "Failed to load verification queue.") });
        }
      })
      .finally(() => {
        if (!cancelled) setCompaniesState((s) => ({ ...s, isLoading: false }));
      });

    // 3. Recent Jobs
    jobService
      .listJobs({ page: 1, per_page: 5, sort_by: "newest" })
      .then(({ data }) => {
        if (!cancelled) setRecentJobs(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setJobsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load recent jobs.") });
        }
      })
      .finally(() => {
        if (!cancelled) setJobsState((s) => ({ ...s, isLoading: false }));
      });

    // 4. Recent Applications
    applicationService
      .searchApplications({ page: 1, per_page: 5, sort_by: "newest" })
      .then(({ data }) => {
        if (!cancelled) setRecentApplications(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setApplicationsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load applications.") });
        }
      })
      .finally(() => {
        if (!cancelled) setApplicationsState((s) => ({ ...s, isLoading: false }));
      });

    // 5. Recent Interviews
    interviewService
      .searchInterviews({ page: 1, per_page: 5, sort_by: "newest" })
      .then(({ data }) => {
        if (!cancelled) setRecentInterviews(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setInterviewsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load recent interviews.") });
        }
      })
      .finally(() => {
        if (!cancelled) setInterviewsState((s) => ({ ...s, isLoading: false }));
      });

    // 6. Notifications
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
  };

  useEffect(() => {
    const cancelFn = loadDashboardData();
    return () => cancelFn();
  }, []);

  const handleVerifyCompany = async (companyId) => {
    await companyService.verifyCompany(companyId, "Verified via Admin Dashboard");
    // Update local state immediately
    setPendingCompanies((prev) => prev.filter((c) => c.id !== companyId));
    if (adminStats?.companies) {
      setAdminStats((prev) => ({
        ...prev,
        companies: {
          ...prev.companies,
          verified: (prev.companies.verified ?? 0) + 1,
          pending: Math.max(0, (prev.companies.pending ?? 1) - 1),
        },
      }));
    }
  };

  // Extract stat tile values
  const totalStudents = adminStats?.students?.total ?? 0;
  const totalCompanies = adminStats?.companies?.total ?? 0;
  const verifiedCompanies = adminStats?.companies?.verified ?? 0;
  const pendingCount = adminStats?.companies?.pending ?? pendingCompanies.length;
  const activeJobsCount = adminStats?.jobs?.active ?? 0;
  const totalApplications = adminStats?.applications?.total ?? 0;
  const scheduledInterviews = adminStats?.interviews?.scheduled ?? 0;
  const placementRate = adminStats?.placements?.placement_rate ?? 0;

  return (
    <div className="space-y-6">
      {user && (
        <p className="text-sm text-gray-500">
          Welcome back, {user.first_name ?? "Admin"}. Overview of live recruitment operations and platform analytics.
        </p>
      )}

      {/* ---- Top-level stat tiles ---- */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatisticsCard
          title="Total Students"
          icon="🎓"
          value={totalStudents}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
        <StatisticsCard
          title="Total Companies"
          icon="🏢"
          value={totalCompanies}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
        <StatisticsCard
          title="Verified Companies"
          icon="✅"
          value={verifiedCompanies}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
        <StatisticsCard
          title="Pending Verifications"
          icon="⏳"
          value={pendingCount}
          isLoading={statsState.isLoading || companiesState.isLoading}
          error={statsState.error || companiesState.error}
        />
        <StatisticsCard
          title="Active Jobs"
          icon="💼"
          value={activeJobsCount}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
        <StatisticsCard
          title="Total Applications"
          icon="📄"
          value={totalApplications}
          isLoading={statsState.isLoading || applicationsState.isLoading}
          error={statsState.error || applicationsState.error}
        />
        <StatisticsCard
          title="Scheduled Interviews"
          icon="🗓️"
          value={scheduledInterviews}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
        <StatisticsCard
          title="Placement Rate"
          icon="📊"
          value={`${placementRate}%`}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
      </div>

      {/* ---- Analytics & Overview Row ---- */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <SystemOverviewCard
          totalStudents={totalStudents}
          totalCompanies={totalCompanies}
          verifiedCompanies={verifiedCompanies}
          activeJobs={activeJobsCount}
          scheduledInterviews={scheduledInterviews}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
        <ApplicationStatusBreakdownCard
          stats={adminStats?.applications ?? {}}
          placementRate={placementRate}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
      </div>

      {/* ---- Verification Queue ---- */}
      <VerificationQueueCard
        companies={pendingCompanies}
        isLoading={companiesState.isLoading}
        error={companiesState.error}
        onVerify={handleVerifyCompany}
      />

      {/* ---- Recent Activity (Jobs / Applications / Interviews) ---- */}
      <RecentActivityCard
        jobs={recentJobs}
        jobsLoading={jobsState.isLoading}
        jobsError={jobsState.error}
        applications={recentApplications}
        applicationsLoading={applicationsState.isLoading}
        applicationsError={applicationsState.error}
        interviews={recentInterviews}
        interviewsLoading={interviewsState.isLoading}
        interviewsError={interviewsState.error}
      />
    </div>
  );
}
