import { useState } from "react";

import * as companyService from "../../services/companyService";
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
 * CompanyLogoCard — upload, preview, and remove the company logo.
 *
 * Self-contained: both upload and remove act immediately rather than
 * waiting for the parent profile form's submit. Uploads go through
 * companyService.updateMyProfile() as multipart form data (a "logo"
 * file field); removal sends a plain JSON payload clearing the logo
 * URL — axios picks the right content type automatically based on
 * whether the payload is a FormData instance or a plain object. There
 * is no dedicated logo-upload/remove service function to call.
 *
 * NOTE: assumes the backend accepts a "logo" file field on
 * PUT /companies/me and returns/accepts a "logo_url" field. Adjust the
 * field names here if the backend's actual contract differs.
 *
 * @param {{ logoUrl?: string|null, onChange?: (profile: object) => void }} props
 */
export default function CompanyLogoCard({ logoUrl = null, onChange }) {
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0] ?? null;
    setFile(selected);
    setPreviewUrl(selected ? URL.createObjectURL(selected) : null);
  };

  const handleUpload = async () => {
    if (!file) return;
    setIsSaving(true);
    setError(null);
    setSuccess(null);

    try {
      const formData = new FormData();
      formData.append("logo", file);

      const { data } = await companyService.updateMyProfile(formData);
      setSuccess("Logo uploaded successfully.");
      setFile(null);
      setPreviewUrl(null);
      onChange?.(data?.data ?? null);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to upload logo. Please try again."));
    } finally {
      setIsSaving(false);
    }
  };

  const handleRemove = async () => {
    setIsSaving(true);
    setError(null);
    setSuccess(null);

    try {
      const { data } = await companyService.updateMyProfile({ logo_url: null });
      setSuccess("Logo removed.");
      setFile(null);
      setPreviewUrl(null);
      onChange?.(data?.data ?? null);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to remove logo. Please try again."));
    } finally {
      setIsSaving(false);
    }
  };

  const displayUrl = previewUrl ?? logoUrl;

  return (
    <Card title="Company Logo" subtitle="Shown to students on your job postings and company profile.">
      {error && <Alert variant="error" className="mt-3">{error}</Alert>}
      {success && <Alert variant="success" className="mt-3">{success}</Alert>}

      <div className="mt-4 flex items-center gap-4">
        <div className="flex h-20 w-20 shrink-0 items-center justify-center overflow-hidden rounded-md border border-gray-200 bg-gray-50">
          {displayUrl ? (
            <img src={displayUrl} alt="Company logo" className="h-full w-full object-cover" />
          ) : (
            <span className="text-xs text-gray-400">No logo</span>
          )}
        </div>

        <div className="flex-1 space-y-2">
          <input
            type="file"
            accept="image/*"
            onChange={handleFileChange}
            className="block w-full text-sm text-gray-600 file:mr-4 file:rounded-md file:border-0
                       file:bg-indigo-50 file:px-4 file:py-2 file:text-sm file:font-medium
                       file:text-indigo-700 hover:file:bg-indigo-100"
          />
          <div className="flex gap-2">
            <Button type="button" onClick={handleUpload} disabled={!file} isLoading={isSaving}>
              {isSaving ? "Saving…" : "Upload"}
            </Button>
            {logoUrl && (
              <Button type="button" variant="outline" onClick={handleRemove} disabled={isSaving}>
                Remove
              </Button>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
}
