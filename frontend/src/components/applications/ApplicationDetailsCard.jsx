import Card from "../ui/Card";
import Badge from "../ui/Badge";
import Button from "../ui/Button";
import { downloadOfferLetter } from "../../services/applicationService";
import { useState } from "react";

const STATUS_VARIANTS = {
  applied: "secondary",
  under_review: "info",
  shortlisted: "info",
  interview_scheduled: "warning",
  selected: "success",
  rejected: "danger",
};

function formatStatusLabel(status) {
  return status?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "—";
}

/**
 * ApplicationDetailsCard — read-only display of job, student, company,
 * status, applied date, resume, and cover letter for one application.
 *
 * Includes dynamic Offer Letter PDF download trigger for selected candidates.
 *
 * @param {{ application: object }} props
 */
export default function ApplicationDetailsCard({ application }) {
  const [downloading, setDownloading] = useState(false);

  if (!application) return null;

  const job = application.job ?? {};
  const student = application.student ?? {};
  const company = job.company ?? {};

  const handleDownloadOfferLetter = async () => {
    try {
      setDownloading(true);
      const response = await downloadOfferLetter(application.id);
      const blob = new Blob([response.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `Offer_Letter_App_${application.id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert("Failed to download offer letter. Please try again.");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <Card>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">{job.title ?? `Job #${application.job_id}`}</h1>
          <p className="mt-1 text-sm text-gray-500">{company.name ?? "Company"}</p>
        </div>
        <div className="flex flex-col items-end gap-2">
          <Badge variant={STATUS_VARIANTS[application.status] ?? "secondary"} className="shrink-0">
            {formatStatusLabel(application.status)}
          </Badge>
          {String(application.status).toLowerCase() === "selected" && (
            <Button
              variant="outline"
              size="xs"
              onClick={handleDownloadOfferLetter}
              disabled={downloading}
              className="mt-1 flex items-center gap-1 border-emerald-600 text-emerald-700 hover:bg-emerald-50"
            >
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              {downloading ? "Generating..." : "Download Offer Letter (PDF)"}
            </Button>
          )}
        </div>
      </div>

      <dl className="mt-5 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="font-medium text-gray-500">Applied On</dt>
          <dd className="text-gray-700">
            {application.applied_at
              ? new Date(application.applied_at).toLocaleString()
              : application.created_at
              ? new Date(application.created_at).toLocaleString()
              : "—"}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-gray-500">Location</dt>
          <dd className="text-gray-700">{job.location ?? "—"}</dd>
        </div>
      </dl>

      <div className="mt-5 border-t border-gray-100 pt-5">
        <h2 className="text-sm font-semibold text-gray-900">Student</h2>
        <dl className="mt-2 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="font-medium text-gray-500">Name</dt>
            <dd className="text-gray-700">
              {student.first_name ? `${student.first_name} ${student.last_name ?? ""}` : "—"}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Register Number</dt>
            <dd className="text-gray-700">{student.roll_number ?? "—"}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Department</dt>
            <dd className="text-gray-700">{student.department ?? "—"}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">CGPA</dt>
            <dd className="text-gray-700">{student.cgpa ?? "—"}</dd>
          </div>
        </dl>
        {student.resume_url && (
          <a
            href={student.resume_url}
            target="_blank"
            rel="noreferrer"
            className="mt-3 inline-block text-sm font-medium text-indigo-600 hover:text-indigo-500"
          >
            View Resume
          </a>
        )}
      </div>

      {application.cover_letter && (
        <div className="mt-5 border-t border-gray-100 pt-5">
          <h2 className="text-sm font-semibold text-gray-900">Cover Letter</h2>
          <p className="mt-2 whitespace-pre-line text-sm text-gray-600">{application.cover_letter}</p>
        </div>
      )}
    </Card>
  );
}
