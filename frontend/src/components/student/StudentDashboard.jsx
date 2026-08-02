import { useEffect, useState } from "react";

import * as studentService from "../../services/studentService";
import * as applicationService from "../../services/applicationService";
import * as interviewService from "../../services/interviewService";
import * as notificationService from "../../services/notificationService";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

const cardClass = "rounded-lg border border-gray-200 bg-white p-5 shadow-sm";

function StatCard({ label, value }) {
  return (
    <div className={cardClass}>
      <p className="text-sm font-medium text-gray-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-gray-900">{value}</p>
    </div>
  );
}

function SectionCard({ title, isLoading, error, isEmpty, emptyMessage, children }) {
  return (
    <section className={cardClass}>
      <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
      <div className="mt-3">
        {isLoading && <p className="text-sm text-gray-400">Loading…</p>}
        {!isLoading && error && (
          <p className="text-sm text-red-600">{error}</p>
        )}
        {!isLoading && !error && isEmpty && (
          <p className="text-sm text-gray-400">{emptyMessage}</p>
        )}
        {!isLoading && !error && !isEmpty && children}
      </div>
    </section>
  );
}

/**
 * StudentDashboard — profile summary, key stats, and recent-activity
 * previews (applications / interviews / notifications), each fetched
 * and rendered independently so one failing request doesn't blank the
 * rest of the dashboard.
 *
 * NOTE: field names read off the profile (department, cgpa,
 * batch_year, is_eligible) mirror the Student model as best known.
 * "Placement status" is derived from whether any application has
 * status "selected", since there's no dedicated placement-status field
 * on the known profile shape — adjust if the backend exposes one
 * directly.
 */
export default function StudentDashboard() {
  const [profile, setProfile] = useState(null);
  const [profileState, setProfileState] = useState({ isLoading: true, error: null });

  const [applications, setApplications] = useState([]);
  const [applicationsState, setApplicationsState] = useState({ isLoading: true, error: null });

  const [interviews, setInterviews] = useState([]);
  const [interviewsState, setInterviewsState] = useState({ isLoading: true, error: null });

  const [notifications, setNotifications] = useState([]);
  const [notificationsState, setNotificationsState] = useState({ isLoading: true, error: null });

  useEffect(() => {
    let cancelled = false;

    studentService
      .getMyProfile()
      .then(({ data }) => {
        if (!cancelled) setProfile(data?.data ?? null);
      })
      .catch((err) => {
        if (!cancelled) {
          setProfileState({ isLoading: false, error: extractErrorMessage(err, "Failed to load profile.") });
          return;
        }
      })
      .finally(() => {
        if (!cancelled) setProfileState((s) => ({ ...s, isLoading: false }));
      });

    applicationService
      .listMyApplications({ page: 1, per_page: 5, sort_by: "newest" })
      .then(({ data }) => {
        if (!cancelled) setApplications(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setApplicationsState({
            isLoading: false,
            error: extractErrorMessage(err, "Failed to load recent applications."),
          });
          return;
        }
      })
      .finally(() => {
        if (!cancelled) setApplicationsState((s) => ({ ...s, isLoading: false }));
      });

    interviewService
      .listStudentInterviews({ page: 1, per_page: 5, sort_by: "upcoming" })
      .then(({ data }) => {
        if (!cancelled) setInterviews(data?.data?.items ?? []);
      })
      .catch((err) => {
        if (!cancelled) {
          setInterviewsState({
            isLoading: false,
            error: extractErrorMessage(err, "Failed to load upcoming interviews."),
          });
          return;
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
          return;
        }
      })
      .finally(() => {
        if (!cancelled) setNotificationsState((s) => ({ ...s, isLoading: false }));
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const isPlaced = applications.some((app) => app.status === "selected");

  return (
    <div className="space-y-6">
      {/* ---- Profile summary ---- */}
      <section className={cardClass}>
        <h2 className="text-lg font-semibold text-gray-900">Profile Summary</h2>
        {profileState.isLoading && <p className="mt-2 text-sm text-gray-400">Loading…</p>}
        {!profileState.isLoading && profileState.error && (
          <p className="mt-2 text-sm text-red-600">{profileState.error}</p>
        )}
        {!profileState.isLoading && !profileState.error && profile && (
          <div className="mt-2 text-sm text-gray-600">
            <p className="text-base font-medium text-gray-900">
              {profile.first_name} {profile.last_name}
            </p>
            <p>{profile.email}</p>
            <p>Register No: {profile.roll_number ?? "—"}</p>
          </div>
        )}
      </section>

      {/* ---- Stat cards ---- */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatCard label="CGPA" value={profileState.isLoading ? "…" : profile?.cgpa ?? "—"} />
        <StatCard
          label="Department"
          value={profileState.isLoading ? "…" : profile?.department ?? "—"}
        />
        <StatCard
          label="Batch"
          value={profileState.isLoading ? "…" : profile?.batch_year ?? "—"}
        />
        <StatCard
          label="Placement Status"
          value={applicationsState.isLoading ? "…" : isPlaced ? "Placed" : "Seeking"}
        />
      </div>

      {/* ---- Recent applications ---- */}
      <SectionCard
        title="Recent Applications"
        isLoading={applicationsState.isLoading}
        error={applicationsState.error}
        isEmpty={applications.length === 0}
        emptyMessage="You haven't applied to any jobs yet."
      >
        <ul className="divide-y divide-gray-100">
          {applications.map((app) => (
            <li key={app.id} className="flex items-center justify-between py-2 text-sm">
              <span className="text-gray-700">{app.job?.title ?? `Application #${app.id}`}</span>
              <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-600">
                {app.status}
              </span>
            </li>
          ))}
        </ul>
      </SectionCard>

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
                {interview.job?.title ?? `Interview #${interview.id}`} — Round{" "}
                {interview.round_number}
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
