import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";

import * as companyService from "../../services/companyService";
import CompanyLogoCard from "./CompanyLogoCard";
import Card from "../ui/Card";
import Input from "../ui/Input";
import Textarea from "../ui/Textarea";
import Button from "../ui/Button";
import Alert from "../ui/Alert";
import Skeleton from "../ui/Skeleton";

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
    return <Skeleton variant="card" />;
  }

  if (loadError) {
    return <Alert variant="error">{loadError}</Alert>;
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-6">
      {saveError && <Alert variant="error">{saveError}</Alert>}
      {saveSuccess && <Alert variant="success">Profile saved successfully.</Alert>}

      {/* ---- Company details ---- */}
      <Card title="Company Details">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <Input
              id="name"
              type="text"
              label="Company Name"
              error={errors.name?.message}
              {...register("name", { required: "Company name is required." })}
            />
          </div>

          <div className="sm:col-span-2">
            <Textarea id="description" label="Description" rows={4} {...register("description")} />
          </div>

          <Input
            id="website"
            type="text"
            label="Website"
            placeholder="https://example.com"
            error={errors.website?.message}
            {...register("website", { pattern: { value: URL_PATTERN, message: "Enter a valid URL." } })}
          />

          <Input id="industry" type="text" label="Industry" {...register("industry")} />

          <Input
            id="company_size"
            type="text"
            label="Company Size"
            placeholder="e.g. 51-200 employees"
            {...register("company_size")}
          />

          <Input
            id="headquarters"
            type="text"
            label="Headquarters"
            placeholder="City, Country"
            {...register("headquarters")}
          />
        </div>
      </Card>

      {/* ---- Contact information ---- */}
      <Card title="Contact Information">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Input
            id="contact_email"
            type="email"
            label="Contact Email"
            error={errors.contact_email?.message}
            {...register("contact_email", {
              pattern: { value: EMAIL_PATTERN, message: "Enter a valid email address." },
            })}
          />

          <Input id="contact_phone" type="tel" label="Contact Phone" {...register("contact_phone")} />
        </div>
      </Card>

      <Button type="submit" isLoading={isSubmitting}>
        {isSubmitting ? "Saving…" : "Save Profile"}
      </Button>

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
