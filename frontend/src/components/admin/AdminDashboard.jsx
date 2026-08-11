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

  const [exportingType, setExportingType] = useState(null);

  const handleExportData = async (recordType) => {
    try {
      setExportingType(recordType);
      const response = await adminService.exportAdminData(recordType);
      const blob = new Blob([response.data], { type: "text/csv;charset=utf-8;" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `Placement_Cell_Export_${recordType}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert(`Failed to export ${recordType} data records.`);
    } finally {
      setExportingType(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 rounded-xl border border-blue-100 bg-gradient-to-r from-blue-50/80 to-indigo-50/80 p-4">
        <div>
          <h2 className="text-base font-semibold text-gray-900">Administrative Reports & Data Export</h2>
          <p className="text-xs text-gray-500">Download formatted CSV records for placement audits and institutional reporting.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => handleExportData("placements")}
            disabled={exportingType === "placements"}
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-white px-3 py-1.5 text-xs font-medium text-indigo-700 shadow-sm hover:bg-indigo-50 disabled:opacity-50"
          >
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            {exportingType === "placements" ? "Exporting..." : "Export Placements CSV"}
          </button>
          <button
            type="button"
            onClick={() => handleExportData("applications")}
            disabled={exportingType === "applications"}
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-white px-3 py-1.5 text-xs font-medium text-indigo-700 shadow-sm hover:bg-indigo-50 disabled:opacity-50"
          >
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            {exportingType === "applications" ? "Exporting..." : "Export Pipeline CSV"}
          </button>
          <button
            type="button"
            onClick={() => handleExportData("companies")}
            disabled={exportingType === "companies"}
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-white px-3 py-1.5 text-xs font-medium text-indigo-700 shadow-sm hover:bg-indigo-50 disabled:opacity-50"
          >
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            {exportingType === "companies" ? "Exporting..." : "Export Companies CSV"}
          </button>
        </div>
      </div>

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
