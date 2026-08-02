import { useEffect, useState } from "react";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as interviewService from "../../services/interviewService";

import InterviewFilters from "../../components/interviews/InterviewFilters";
import InterviewCard from "../../components/interviews/InterviewCard";
import InterviewTable from "../../components/interviews/InterviewTable";
import InterviewStatistics from "../../components/interviews/InterviewStatistics";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/** Converts an HTML date input value ("YYYY-MM-DD") to a start/end-of-day ISO datetime. */
function toIsoRangeBound(dateValue, endOfDay) {
  if (!dateValue) return undefined;
  return `${dateValue}T${endOfDay ? "23:59:59" : "00:00:00"}`;
}

function fetchFnForRole(role) {
  if (role === ROLES.STUDENT) return interviewService.listStudentInterviews;
  if (role === ROLES.COMPANY) return interviewService.listCompanyInterviews;
  return interviewService.searchInterviews;
}

/**
 * InterviewList page — search/filter/sort/paginate interviews.
 *
 * Student: own interviews, shown as a card grid.
 * Company: interviews for the company's jobs, shown as a table.
 * Admin: all interviews platform-wide, shown as a table.
 *
 * NOTE: student_id/company_id filters are only meaningful for the
 * admin view — student/company callers are already scoped to
 * themselves server-side, so those filter inputs are hidden for them.
 */
export default function InterviewList() {
  const { role } = useAuth();
  const isStudent = role === ROLES.STUDENT;
  const isAdmin = role === ROLES.ADMIN;
  const fetchFn = fetchFnForRole(role);

  const [filters, setFilters] = useState({});
  const [sortBy, setSortBy] = useState("newest");
  const [page, setPage] = useState(1);
  const perPage = 10;

  const [interviews, setInterviews] = useState([]);
  const [pages, setPages] = useState(1);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const [stats, setStats] = useState({ scheduled: 0, completed: 0, cancelled: 0, upcoming: 0, averageScore: null });
  const [statsState, setStatsState] = useState({ isLoading: true, error: null });

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setError(null);

    const params = {
      page,
      per_page: perPage,
      sort_by: sortBy,
      ...filters,
      scheduled_after: toIsoRangeBound(filters.scheduled_after, false),
      scheduled_before: toIsoRangeBound(filters.scheduled_before, true),
    };

    fetchFn(params)
      .then(({ data }) => {
        if (cancelled) return;
        setInterviews(data?.data?.items ?? []);
        setPages(data?.data?.pages ?? 1);
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err, "Failed to load interviews."));
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, sortBy, filters, role]);

  useEffect(() => {
    let cancelled = false;
    setStatsState({ isLoading: true, error: null });

    const countFor = (extraParams) =>
      fetchFn({ page: 1, per_page: 1, ...extraParams }).then((res) => res?.data?.data?.total ?? 0);

    Promise.all([
      countFor({ status: "scheduled" }),
      countFor({ status: "completed" }),
      countFor({ status: "cancelled" }),
      countFor({ status: "scheduled", scheduled_after: new Date().toISOString() }),
      fetchFn({ page: 1, per_page: 100, status: "completed" }),
    ])
      .then(([scheduled, completed, cancelled, upcoming, completedRes]) => {
        if (cancelled) return;
        const completedItems = completedRes?.data?.data?.items ?? [];
        const scores = completedItems.map((i) => i.score).filter((s) => s != null).map(Number);
        const averageScore = scores.length > 0 ? scores.reduce((a, b) => a + b, 0) / scores.length : null;
        setStats({ scheduled, completed, cancelled, upcoming, averageScore });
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
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [role]);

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
        {isStudent ? "My Interviews" : isAdmin ? "All Interviews" : "Interviews"}
      </h1>

      <InterviewStatistics
        scheduled={stats.scheduled}
        completed={stats.completed}
        cancelled={stats.cancelled}
        upcoming={stats.upcoming}
        averageScore={stats.averageScore}
        isLoading={statsState.isLoading}
        error={statsState.error}
      />

      <InterviewFilters
        filters={filters}
        sortBy={sortBy}
        onFilterChange={handleFilterChange}
        onSortChange={handleSortChange}
        showStudentCompanyFilters={isAdmin}
      />

      {isLoading && <p className="text-sm text-gray-400">Loading interviews…</p>}
      {!isLoading && error && (
        <p className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">{error}</p>
      )}

      {!isLoading && !error && !isStudent && (
        <InterviewTable
          interviews={interviews}
          showStudentColumn
          sortBy={sortBy}
          onSortChange={handleSortChange}
          page={page}
          pages={pages}
          onPageChange={setPage}
        />
      )}

      {!isLoading && !error && isStudent && (
        <>
          {interviews.length === 0 && <p className="text-sm text-gray-400">No interviews scheduled.</p>}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {interviews.map((interview) => (
              <InterviewCard key={interview.id} interview={interview} />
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
