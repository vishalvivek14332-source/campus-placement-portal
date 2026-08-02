import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";

import * as studentService from "../../services/studentService";
import AcademicInfoCard from "./AcademicInfoCard";
import SkillsCard from "./SkillsCard";
import ResumeCard from "./ResumeCard";

const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";
const errorClass = "mt-1 text-sm text-red-600";
const URL_PATTERN = /^https?:\/\/.+\..+/;

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * StudentProfileForm — loads the student's existing profile and lets
 * them edit personal details, academic details, skills, links, and
 * (via a nested, self-contained ResumeCard) their resume.
 *
 * NOTE: field names sent on save (github_url, linkedin_url,
 * portfolio_url, skills, plus everything in AcademicInfoCard) mirror
 * the Student model as best known; adjust if the backend's actual
 * student schema field names differ.
 */
export default function StudentProfileForm() {
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [saveError, setSaveError] = useState(null);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [skills, setSkills] = useState([]);
  const [resumeUrl, setResumeUrl] = useState(null);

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

    studentService
      .getMyProfile()
      .then(({ data }) => {
        if (cancelled) return;
        const profile = data?.data ?? {};
        reset({
          first_name: profile.first_name ?? "",
          last_name: profile.last_name ?? "",
          email: profile.email ?? "",
          github_url: profile.github_url ?? "",
          linkedin_url: profile.linkedin_url ?? "",
          portfolio_url: profile.portfolio_url ?? "",
          roll_number: profile.roll_number ?? "",
          department: profile.department ?? "",
          degree: profile.degree ?? "",
          batch_year: profile.batch_year ?? "",
          cgpa: profile.cgpa ?? "",
          backlogs: profile.backlogs ?? 0,
        });
        setSkills(profile.skills ?? []);
        setResumeUrl(profile.resume_url ?? null);
      })
      .catch((err) => {
        if (!cancelled) {
          setLoadError(extractErrorMessage(err, "Failed to load your profile."));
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
      const { data } = await studentService.updateMyProfile({
        first_name: formData.first_name,
        last_name: formData.last_name,
        github_url: formData.github_url || null,
        linkedin_url: formData.linkedin_url || null,
        portfolio_url: formData.portfolio_url || null,
        roll_number: formData.roll_number,
        department: formData.department,
        degree: formData.degree,
        batch_year: Number(formData.batch_year),
        cgpa: Number(formData.cgpa),
        backlogs: Number(formData.backlogs) || 0,
        skills,
      });
      setSaveSuccess(true);
      const profile = data?.data;
      if (profile?.resume_url !== undefined) setResumeUrl(profile.resume_url);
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

      {/* ---- Personal details ---- */}
      <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">Personal Details</h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="first_name" className={labelClass}>
              First Name
            </label>
            <input
              id="first_name"
              type="text"
              className={inputClass}
              {...register("first_name", { required: "First name is required." })}
            />
            {errors.first_name && <p className={errorClass}>{errors.first_name.message}</p>}
          </div>

          <div>
            <label htmlFor="last_name" className={labelClass}>
              Last Name
            </label>
            <input
              id="last_name"
              type="text"
              className={inputClass}
              {...register("last_name", { required: "Last name is required." })}
            />
            {errors.last_name && <p className={errorClass}>{errors.last_name.message}</p>}
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="email" className={labelClass}>
              Email
            </label>
            <input
              id="email"
              type="email"
              disabled
              className={`${inputClass} cursor-not-allowed bg-gray-100 text-gray-500`}
              {...register("email")}
            />
          </div>

          <div>
            <label htmlFor="github_url" className={labelClass}>
              GitHub
            </label>
            <input
              id="github_url"
              type="text"
              placeholder="https://github.com/username"
              className={inputClass}
              {...register("github_url", {
                pattern: { value: URL_PATTERN, message: "Enter a valid URL." },
              })}
            />
            {errors.github_url && <p className={errorClass}>{errors.github_url.message}</p>}
          </div>

          <div>
            <label htmlFor="linkedin_url" className={labelClass}>
              LinkedIn
            </label>
            <input
              id="linkedin_url"
              type="text"
              placeholder="https://linkedin.com/in/username"
              className={inputClass}
              {...register("linkedin_url", {
                pattern: { value: URL_PATTERN, message: "Enter a valid URL." },
              })}
            />
            {errors.linkedin_url && <p className={errorClass}>{errors.linkedin_url.message}</p>}
          </div>

          <div>
            <label htmlFor="portfolio_url" className={labelClass}>
              Portfolio
            </label>
            <input
              id="portfolio_url"
              type="text"
              placeholder="https://yourportfolio.com"
              className={inputClass}
              {...register("portfolio_url", {
                pattern: { value: URL_PATTERN, message: "Enter a valid URL." },
              })}
            />
            {errors.portfolio_url && (
              <p className={errorClass}>{errors.portfolio_url.message}</p>
            )}
          </div>
        </div>
      </section>

      {/* ---- Academic details ---- */}
      <AcademicInfoCard register={register} errors={errors} />

      {/* ---- Skills ---- */}
      <SkillsCard skills={skills} onChange={setSkills} />

      <button
        type="submit"
        disabled={isSubmitting}
        className="rounded-md bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm
                   hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500
                   focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isSubmitting ? "Saving…" : "Save Profile"}
      </button>

      {/* ---- Resume (uploads independently of the form above) ---- */}
      <ResumeCard resumeUrl={resumeUrl} onUploaded={(profile) => {
        if (profile?.resume_url !== undefined) setResumeUrl(profile.resume_url);
      }} />
    </form>
  );
}
