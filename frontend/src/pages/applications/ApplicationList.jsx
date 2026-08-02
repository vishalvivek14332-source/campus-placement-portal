import { useEffect, useState } from "react";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as applicationService from "../../services/applicationService";

import ApplicationFilters from "../../components/applications/ApplicationFilters";
import ApplicationCard from "../../components/applications/ApplicationCard";
import ApplicationTable from "../../components/applications/ApplicationTable";
import ApplicationStatistics from "../../components/applications/ApplicationStatistics";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

const STATUS_KEYS = {
  pending: ["applied", "under_review"],
  shortlisted: ["shortlisted"],
  interviewScheduled: ["interview_scheduled"],
  selected: ["selected"],
  rejected: ["rejected"],
};

/**
 * ApplicationList page — search/filter/sort/paginate applications.
 *
 * Student: own applications, shown as a card grid
 * (applicationService.listMyApplications).
 * Company: applicants for the company's jobs, shown as a table
 * (applicationService.listCompanyApplications).
 * Admin: NOT AVAILABLE — applicationService has no admin-wide search
 * function (only listMyApplications/listCompanyApplications exist),
 * so this view shows an explicit "not available" message rather than
 * fabricated data. Adding an admin-scoped applicationService function
 * would resolve this.
 *
 * NOTE: assumes the list endpoints accept
 * search/status/company/job/applied_after/applied_before/sort_by/page/
 * per_page as query params; adjust if the backend's actual filter
 * contract differs.
 */
export default function ApplicationList() {
  const { role } = useAuth();
  const isCompany = role === ROLES.COMPANY;
  const isAdmin = role === ROLES.ADMIN;

  const [filters, setFilters] = useState({});
  const [sortBy, setSortBy] = useState("newest");
  const [page, setPage] = useState(1);
  const perPage = 10;

  const [applications, setApplications] = useState([]);
  const [pages, setPages] = useState(1);
  const [isLoading, setIsLoading] = useState(!isAdmin);
  const [error, setError] = useState(
    isAdmin
      ? "Application data is not available for admins: the current service layer has no admin-wide applications endpoint."
      : null
  );

  const [stats, setStats] = useState({
    total: 0,
    pending: 0,
    shortlisted: 0,
    interviewScheduled: 0,
    selected: 0,
    rejected: 0,
  });
  const [statsState, setStatsState] = useState({ isLoading: !isAdmin, error: null });

  useEffect(() => {
    if (isAdmin) return;
    let cancelled = false;
    setIsLoading(true);
    setError(null);

    const params = { page, per_page: perPage, sort_by: sortBy, ...filters };
    const fetchFn = isCompany
      ? applicationService.listCompanyApplications
      : applicationService.listMyApplications;

    fetchFn(params)
      .then(({ data }) => {
        if (cancelled) return;
        setApplications(data?.data?.items ?? []);
        setPages(data?.data?.pages ?? 1);
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err, "Failed to load applications."));
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [page, sortBy, filters, isCompany, isAdmin]);

  useEffect(() => {
    if (isAdmin) return;
    let cancelled = false;
    setStatsState({ isLoading: true, error: null });

    const fetchFn = isCompany
      ? applicationService.listCompanyApplications
      : applicationService.listMyApplications;

    const countFor = (status) => fetchFn({ page: 1, per_page: 1, status }).then((res) => res?.data?.data?.total ?? 0);
    const sumStatuses = (statuses) =>
      Promise.all(statuses.map(countFor)).then((counts) => counts.reduce((a, b) => a + b, 0));

    Promise.all([
      fetchFn({ page: 1, per_page: 1 }).then((res) => res?.data?.data?.total ?? 0),
      sumStatuses(STATUS_KEYS.pending),
      sumStatuses(STATUS_KEYS.shortlisted),
      sumStatuses(STATUS_KEYS.interviewScheduled),
      sumStatuses(STATUS_KEYS.selected),
      sumStatuses(STATUS_KEYS.rejected),
    ])
      .then(([total, pending, shortlisted, interviewScheduled, selected, rejected]) => {
        if (cancelled) return;
        setStats({ total, pending, shortlisted, interviewScheduled, selected, rejected });
      })
      .catch((err) => {
        if (!cancelled) {
          setStatsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load statistics.") });
        }
      })
      .finally(() => {
        if (!cancelled) setStatsState((s) => ({ ...s, isLoading: false }));
      });

    return () => {
      cancelled = true;
    };
  }, [isCompany, isAdmin]);

  const handleFilterChange = (patch) => {
    setPage(1);
    setFilters((prev) => ({ ...prev, ...patch }));
  };

  const handleSortChange = (nextSort) => {
    setPage(1);
    setSortBy(nextSort);
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <h1 className="text-2xl font-semibold text-gray-900">
        {isCompany ? "Applicants" : isAdmin ? "Applications" : "My Applications"}
      </h1>

      {isAdmin && (
        <p className="rounded-md bg-yellow-50 border border-yellow-200 px-4 py-3 text-sm text-yellow-800">
          {error}
        </p>
      )}

      {!isAdmin && (
        <>
          <ApplicationStatistics
            total={stats.total}
            pending={stats.pending}
            shortlisted={stats.shortlisted}
            interviewScheduled={stats.interviewScheduled}
            selected={stats.selected}
            rejected={stats.rejected}
            isLoading={statsState.isLoading}
            error={statsState.error}
          />

          <ApplicationFilters
            filters={filters}
            sortBy={sortBy}
            onFilterChange={handleFilterChange}
            onSortChange={handleSortChange}
          />

          {isLoading && <p className="text-sm text-gray-400">Loading applications…</p>}
          {!isLoading && error && (
            <p className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
              {error}
            </p>
          )}

          {!isLoading && !error && isCompany && (
            <ApplicationTable
              applications={applications}
              showCompanyColumn={false}
              sortBy={sortBy}
              onSortChange={handleSortChange}
              page={page}
              pages={pages}
              onPageChange={setPage}
            />
          )}

          {!isLoading && !error && !isCompany && (
            <>
              {applications.length === 0 && (
                <p className="text-sm text-gray-400">You haven&apos;t applied to any jobs yet.</p>
              )}
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {applications.map((application) => (
                  <ApplicationCard key={application.id} application={application} />
                ))}
              </div>
              <div className="flex items-center justify-center gap-4 pt-2">
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page <= 1}
                  className="rounded-md border border-gray-300 px-3 py-1 text-sm text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Previous
                </button>
                <span className="text-sm text-gray-500">
                  Page {page} of {pages}
                </span>
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.min(pages, p + 1))}
                  disabled={page >= pages}
                  className="rounded-md border border-gray-300 px-3 py-1 text-sm text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
