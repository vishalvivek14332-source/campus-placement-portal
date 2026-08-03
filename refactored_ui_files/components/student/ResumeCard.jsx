import { useState } from "react";

import * as studentService from "../../services/studentService";
import Card from "../ui/Card";
import Button from "../ui/Button";
import Alert from "../ui/Alert";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * ResumeCard — upload/replace the student's resume file.
 *
 * Self-contained: uploads immediately on click rather than waiting for
 * the parent profile form's submit, since a resume upload is a
 * separate action from editing text fields. Sends the file through
 * studentService.updateMyProfile() as multipart form data (axios sets
 * the correct headers automatically for a FormData body) — there is no
 * dedicated resume-upload service function to call.
 *
 * NOTE: assumes the backend accepts a "resume" file field on
 * PUT /students/me and returns the updated profile (with a resume URL)
 * in the same shape as GET /students/me. Adjust the field name here if
 * the backend's actual multipart field name differs.
 *
 * @param {{ resumeUrl?: string|null, onUploaded?: (profile: object) => void }} props
 */
export default function ResumeCard({ resumeUrl = null, onUploaded }) {
  const [file, setFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);

  const handleUpload = async () => {
    if (!file) return;
    setIsUploading(true);
    setError(null);
    setSuccess(false);

    try {
      const formData = new FormData();
      formData.append("resume", file);

      const { data } = await studentService.updateMyProfile(formData);
      setSuccess(true);
      setFile(null);
      onUploaded?.(data?.data ?? null);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to upload resume. Please try again."));
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <Card title="Resume" subtitle="Upload a PDF resume for recruiters to view alongside your applications.">
      {resumeUrl && (
        <a
          href={resumeUrl}
          target="_blank"
          rel="noreferrer"
          className="inline-block text-sm font-medium text-indigo-600 hover:text-indigo-500"
        >
          View current resume
        </a>
      )}

      {error && <Alert variant="error" className="mt-3">{error}</Alert>}
      {success && <Alert variant="success" className="mt-3">Resume uploaded successfully.</Alert>}

      <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
        <input
          type="file"
          accept="application/pdf"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="block w-full text-sm text-gray-600 file:mr-4 file:rounded-md file:border-0
                     file:bg-indigo-50 file:px-4 file:py-2 file:text-sm file:font-medium
                     file:text-indigo-700 hover:file:bg-indigo-100"
        />
        <Button type="button" onClick={handleUpload} disabled={!file} isLoading={isUploading} className="shrink-0">
          {isUploading ? "Uploading…" : "Upload"}
        </Button>
      </div>
    </Card>
  );
}
