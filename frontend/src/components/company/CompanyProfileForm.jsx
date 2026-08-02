import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";

import * as companyService from "../../services/companyService";
import CompanyLogoCard from "./CompanyLogoCard";

const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";
const errorClass = "mt-1 text-sm text-red-600";
const URL_PATTERN = /^https?:\/\/.+\..+/;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * CompanyProfileForm — loads the company's existing profile and lets
 * them edit company details and contact information. Logo upload is
 * handled by the nested, self-contained CompanyLogoCard.
 *
 * NOTE: field names sent on save (name, description, website,
 * industry, company_size, headquarters, contact_email, contact_phone)
 * mirror the Company model as best known; adjust if the backend's
 * actual company schema field names differ.
 */
export default function CompanyProfileForm() {
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [saveError, setSaveError] = useState(null);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [logoUrl, setLogoUrl] = useState(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm();

  useEffect(() => {
    let cancelled = false;

    setIsLoading(true);
    setLoadError(null);

    companyService
      .getMyProfile()
      .then(({ data }) => {
        if (cancelled) return;
        const profile = data?.data ?? {};
        reset({
          name: profile.name ?? "",
          description: profile.description ?? "",
          website: profile.website ?? "",
          industry: profile.industry ?? "",
          company_size: profile.company_size ?? "",
          headquarters: profile.headquarters ?? "",
          contact_email: profile.contact_email ?? "",
          contact_phone: profile.contact_phone ?? "",
        });
        setLogoUrl(profile.logo_url ?? null);
      })
      .catch((err) => {
        if (!cancelled) {
          setLoadError(extractErrorMessage(err, "Failed to load your company profile."));
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [reset]);

  const onSubmit = async (formData) => {
    setSaveError(null);
    setSaveSuccess(false);

    try {
      await companyService.updateMyProfile({
        name: formData.name,
        description: formData.description || null,
        website: formData.website || null,
        industry: formData.industry || null,
        company_size: formData.company_size || null,
        headquarters: formData.headquarters || null,
        contact_email: formData.contact_email || null,
        contact_phone: formData.contact_phone || null,
      });
      setSaveSuccess(true);
    } catch (err) {
      setSaveError(extractErrorMessage(err, "Failed to save your profile. Please try again."));
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12 text-sm text-gray-500">
        Loading profile…
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
        {loadError}
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-6">
      {saveError && (
        <div className="rounded-md bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
          {saveError}
        </div>
      )}
      {saveSuccess && (
        <div className="rounded-md bg-green-50 border border-green-200 px-4 py-3 text-sm text-green-700">
          Profile saved successfully.
        </div>
      )}

      {/* ---- Company details ---- */}
      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Company Details</h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label htmlFor="name" className={labelClass}>
              Company Name
            </label>
            <input
              id="name"
              type="text"
              className={inputClass}
              {...register("name", { required: "Company name is required." })}
            />
            {errors.name && <p className={errorClass}>{errors.name.message}</p>}
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="description" className={labelClass}>
              Description
            </label>
            <textarea
              id="description"
              rows={4}
              className={inputClass}
              {...register("description")}
            />
            {errors.description && <p className={errorClass}>{errors.description.message}</p>}
          </div>

          <div>
            <label htmlFor="website" className={labelClass}>
              Website
            </label>
            <input
              id="website"
              type="text"
              placeholder="https://example.com"
              className={inputClass}
              {...register("website", {
                pattern: { value: URL_PATTERN, message: "Enter a valid URL." },
              })}
            />
            {errors.website && <p className={errorClass}>{errors.website.message}</p>}
          </div>

          <div>
            <label htmlFor="industry" className={labelClass}>
              Industry
            </label>
            <input
              id="industry"
              type="text"
              className={inputClass}
              {...register("industry")}
            />
            {errors.industry && <p className={errorClass}>{errors.industry.message}</p>}
          </div>

          <div>
            <label htmlFor="company_size" className={labelClass}>
              Company Size
            </label>
            <input
              id="company_size"
              type="text"
              placeholder="e.g. 51-200 employees"
              className={inputClass}
              {...register("company_size")}
            />
            {errors.company_size && <p className={errorClass}>{errors.company_size.message}</p>}
          </div>

          <div>
            <label htmlFor="headquarters" className={labelClass}>
              Headquarters
            </label>
            <input
              id="headquarters"
              type="text"
              placeholder="City, Country"
              className={inputClass}
              {...register("headquarters")}
            />
            {errors.headquarters && <p className={errorClass}>{errors.headquarters.message}</p>}
          </div>
        </div>
      </section>

      {/* ---- Contact information ---- */}
      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Contact Information</h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="contact_email" className={labelClass}>
              Contact Email
            </label>
            <input
              id="contact_email"
              type="email"
              className={inputClass}
              {...register("contact_email", {
                pattern: { value: EMAIL_PATTERN, message: "Enter a valid email address." },
              })}
            />
            {errors.contact_email && <p className={errorClass}>{errors.contact_email.message}</p>}
          </div>

          <div>
            <label htmlFor="contact_phone" className={labelClass}>
              Contact Phone
            </label>
            <input
              id="contact_phone"
              type="tel"
              className={inputClass}
              {...register("contact_phone")}
            />
            {errors.contact_phone && <p className={errorClass}>{errors.contact_phone.message}</p>}
          </div>
        </div>
      </section>

      <button
        type="submit"
        disabled={isSubmitting}
        className="rounded-md bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm
                   hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500
                   focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isSubmitting ? "Saving…" : "Save Profile"}
      </button>

      {/* ---- Logo (uploads independently of the form above) ---- */}
      <CompanyLogoCard
        logoUrl={logoUrl}
        onChange={(profile) => {
          if (profile?.logo_url !== undefined) setLogoUrl(profile.logo_url);
        }}
      />
    </form>
  );
}
