import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as jobService from "../../services/jobService";

import JobFilters from "../../components/jobs/JobFilters";
import JobCard from "../../components/jobs/JobCard";
import JobTable from "../../components/jobs/JobTable";
import JobStatistics from "../../components/jobs/JobStatistics";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * JobList page — search/filter/sort/paginate job postings.
 *
 * Students see a card grid of open jobs; companies see a table of
 * their own postings plus JobStatistics (active/closed/applicants).
 *
 * NOTE: assumes GET /jobs auto-scopes to "my own jobs" for a company
 * caller (no explicit company_id filter is sent); assumes the backend
 * accepts status/department/location/job_type/company/search/sort_by
 * as query params on the same endpoint. Adjust here if the actual
 * contract differs.
 */
export default function JobList() {
  const { role } = useAuth();
  const isCompany = role === ROLES.COMPANY;

  const [filters, setFilters] = useState({});
  const [sortBy, setSortBy] = useState("newest");
  const [page, setPage] = useState(1);
  const perPage = 10;

  const [jobs, setJobs] = useState([]);
  const [pages, setPages] = useState(1);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const [stats, setStats] = useState({ activeJobs: 0, closedJobs: 0 });
  const [statsState, setStatsState] = useState({ isLoading: true, error: null });

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setError(null);

    const params = { page, per_page: perPage, sort_by: sortBy, ...filters };
    // Students only ever browse currently open jobs.
    if (!isCompany && !filters.status) params.status = "open";

    jobService
      .listJobs(params)
      .then(({ data }) => {
        if (cancelled) return;
        setJobs(data?.data?.items ?? []);
        setPages(data?.data?.pages ?? 1);
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err, "Failed to load jobs."));
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [page, sortBy, filters, isCompany]);

  useEffect(() => {
    if (!isCompany) return;
    let cancelled = false;
    setStatsState({ isLoading: true, error: null });

    Promise.all([
      jobService.listJobs({ page: 1, per_page: 1, status: "open" }),
      jobService.listJobs({ page: 1, per_page: 1, status: "closed" }),
    ])
      .then(([openRes, closedRes]) => {
        if (cancelled) return;
        setStats({
          activeJobs: openRes?.data?.data?.total ?? 0,
          closedJobs: closedRes?.data?.data?.total ?? 0,
        });
      })
      .catch((err) => {
        if (!cancelled) {
          setStatsState({ isLoading: false, error: extractErrorMessage(err, "Failed to load job statistics.") });
        }
      })
      .finally(() => {
        if (!cancelled) setStatsState((s) => ({ ...s, isLoading: false }));
      });

    return () => {
      cancelled = true;
    };
  }, [isCompany]);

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
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-gray-900">
          {isCompany ? "My Job Postings" : "Browse Jobs"}
        </h1>
        {isCompany && (
          <Link
            to="/jobs/create"
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500"
          >
            Post New Job
          </Link>
        )}
      </div>

      {isCompany && (
        <JobStatistics
          activeJobs={stats.activeJobs}
          closedJobs={stats.closedJobs}
          totalApplicants={null}
          isLoading={statsState.isLoading}
          error={statsState.error}
        />
      )}

      <JobFilters
        filters={filters}
        sortBy={sortBy}
        onFilterChange={handleFilterChange}
        onSortChange={handleSortChange}
      />

      {isLoading && <p className="text-sm text-gray-400">Loading jobs…</p>}
      {!isLoading && error && (
        <p className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {!isLoading && !error && isCompany && (
        <JobTable
          jobs={jobs}
          sortBy={sortBy}
          onSortChange={handleSortChange}
          page={page}
          pages={pages}
          onPageChange={setPage}
        />
      )}

      {!isLoading && !error && !isCompany && (
        <>
          {jobs.length === 0 && <p className="text-sm text-gray-400">No jobs found.</p>}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {jobs.map((job) => (
              <JobCard key={job.id} job={job} />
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
    </div>
  );
}
