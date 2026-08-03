import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";

import * as studentService from "../../services/studentService";
import AcademicInfoCard from "./AcademicInfoCard";
import SkillsCard from "./SkillsCard";
import ResumeCard from "./ResumeCard";
import Card from "../ui/Card";
import Input from "../ui/Input";
import Button from "../ui/Button";
import Alert from "../ui/Alert";
import Skeleton from "../ui/Skeleton";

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
    return <Skeleton variant="card" />;
  }

  if (loadError) {
    return <Alert variant="error">{loadError}</Alert>;
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-6">
      {saveError && <Alert variant="error">{saveError}</Alert>}
      {saveSuccess && <Alert variant="success">Profile saved successfully.</Alert>}

      {/* ---- Personal details ---- */}
      <Card title="Personal Details">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Input
            id="first_name"
            type="text"
            label="First Name"
            error={errors.first_name?.message}
            {...register("first_name", { required: "First name is required." })}
          />

          <Input
            id="last_name"
            type="text"
            label="Last Name"
            error={errors.last_name?.message}
            {...register("last_name", { required: "Last name is required." })}
          />

          <div className="sm:col-span-2">
            <Input id="email" type="email" label="Email" disabled {...register("email")} />
          </div>

          <Input
            id="github_url"
            type="text"
            label="GitHub"
            placeholder="https://github.com/username"
            error={errors.github_url?.message}
            {...register("github_url", { pattern: { value: URL_PATTERN, message: "Enter a valid URL." } })}
          />

          <Input
            id="linkedin_url"
            type="text"
            label="LinkedIn"
            placeholder="https://linkedin.com/in/username"
            error={errors.linkedin_url?.message}
            {...register("linkedin_url", { pattern: { value: URL_PATTERN, message: "Enter a valid URL." } })}
          />

          <Input
            id="portfolio_url"
            type="text"
            label="Portfolio"
            placeholder="https://yourportfolio.com"
            error={errors.portfolio_url?.message}
            {...register("portfolio_url", { pattern: { value: URL_PATTERN, message: "Enter a valid URL." } })}
          />
        </div>
      </Card>

      {/* ---- Academic details ---- */}
      <AcademicInfoCard register={register} errors={errors} />

      {/* ---- Skills ---- */}
      <SkillsCard skills={skills} onChange={setSkills} />

      <Button type="submit" isLoading={isSubmitting}>
        {isSubmitting ? "Saving…" : "Save Profile"}
      </Button>

      {/* ---- Resume (uploads independently of the form above) ---- */}
      <ResumeCard
        resumeUrl={resumeUrl}
        onUploaded={(profile) => {
          if (profile?.resume_url !== undefined) setResumeUrl(profile.resume_url);
        }}
      />
    </form>
  );
}
