import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import * as jobService from "../../services/jobService";
import * as applicationService from "../../services/applicationService";
import * as companyService from "../../services/companyService";

import JobDetailsCard from "../../components/jobs/JobDetailsCard";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import Badge from "../../components/ui/Badge";
import Spinner from "../../components/ui/Spinner";
import Alert from "../../components/ui/Alert";

function extractErrorMessage(err, fallback) {
  return (
    err?.response?.data?.message ||
    (typeof err?.response?.data?.error === "string" ? err.response.data.error : null) ||
    err?.message ||
    fallback
  );
}

/**
 * JobDetails page — full job view.
 *
 * Student: shows an Apply button, or the existing application's status
 * if one is already on file for this job (checked via
 * applicationService.listMyApplications({ job_id })).
 *
 * Company: if this job belongs to the logged-in company (checked via
 * companyService.getMyProfile()), shows Edit / Close / Reopen actions.
 * Close/Reopen reuse jobService.updateJob() with a status patch — no
 * dedicated close/reopen service function exists.
 *
 * NOTE: ownership/application-lookup logic here is a best-effort
 * client-side check given the current service layer; adjust if the
 * backend exposes a more direct way to determine either.
 */
export default function JobDetails() {
  const { jobId } = useParams();
  const navigate = useNavigate();
  const { role } = useAuth();

  const [job, setJob] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const [application, setApplication] = useState(null);
  const [isApplying, setIsApplying] = useState(false);
  const [applyError, setApplyError] = useState(null);

  const [ownsJob, setOwnsJob] = useState(false);
  const [isUpdatingStatus, setIsUpdatingStatus] = useState(false);
  const [statusError, setStatusError] = useState(null);

  const loadJob = () => {
    setIsLoading(true);
    setError(null);
    return jobService
      .getJobById(jobId)
      .then(({ data }) => setJob(data?.data ?? null))
      .catch((err) => setError(extractErrorMessage(err, "Failed to load this job.")))
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    let cancelled = false;
    loadJob().then(() => {
      if (cancelled) return;
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobId]);

  useEffect(() => {
    if (role !== ROLES.STUDENT) return;
    let cancelled = false;

    applicationService
      .listMyApplications({ job_id: jobId, per_page: 1 })
      .then(({ data }) => {
        if (!cancelled) setApplication(data?.data?.items?.[0] ?? null);
      })
      .catch(() => {
        /* Non-fatal — Apply button just shows as available. */
      });

    return () => {
      cancelled = true;
    };
  }, [role, jobId]);

  useEffect(() => {
    if (role !== ROLES.COMPANY || !job) return;
    let cancelled = false;

    companyService
      .getMyProfile()
      .then(({ data }) => {
        if (!cancelled) setOwnsJob(data?.data?.id === job.company_id);
      })
      .catch(() => {
        /* Non-fatal — company actions just stay hidden. */
      });

    return () => {
      cancelled = true;
    };
  }, [role, job]);

  const handleApply = async () => {
    setIsApplying(true);
    setApplyError(null);
    try {
      const { data } = await applicationService.applyToJob({ job_id: jobId });
      setApplication(data?.data ?? null);
    } catch (err) {
      setApplyError(extractErrorMessage(err, "Failed to submit application."));
    } finally {
      setIsApplying(false);
    }
  };

  const handleStatusChange = async (nextStatus) => {
    setIsUpdatingStatus(true);
    setStatusError(null);
    try {
      await jobService.updateJob(jobId, { status: nextStatus });
      await loadJob();
    } catch (err) {
      setStatusError(extractErrorMessage(err, "Failed to update job status."));
    } finally {
      setIsUpdatingStatus(false);
    }
  };

  if (isLoading) {
    return (
      <div className="mx-auto flex max-w-3xl justify-center px-4 py-8">
        <Spinner />
      </div>
    );
  }

  if (error) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8">
        <Alert variant="error">{error}</Alert>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8">
      <JobDetailsCard job={job} />

      {role === ROLES.STUDENT && (
        <Card>
          {applyError && <Alert variant="error" className="mb-3">{applyError}</Alert>}
          {application ? (
            <div>
              <p className="text-sm font-medium text-gray-700">Your application status</p>
              <Badge variant="info" className="mt-1">
                {application.status}
              </Badge>
            </div>
          ) : (
            <Button onClick={handleApply} isLoading={isApplying} disabled={job?.status !== "open"}>
              {isApplying ? "Applying…" : "Apply"}
            </Button>
          )}
        </Card>
      )}

      {role === ROLES.COMPANY && ownsJob && (
        <Card>
          {statusError && <Alert variant="error" className="mb-3">{statusError}</Alert>}
          <div className="flex gap-3">
            <Link to={`/jobs/${jobId}/edit`}>
              <Button variant="outline">Edit</Button>
            </Link>
            {job?.status === "open" ? (
              <Button variant="danger" onClick={() => handleStatusChange("closed")} isLoading={isUpdatingStatus}>
                {isUpdatingStatus ? "Updating…" : "Close Job"}
              </Button>
            ) : (
              <Button variant="success" onClick={() => handleStatusChange("open")} isLoading={isUpdatingStatus}>
                {isUpdatingStatus ? "Updating…" : "Reopen Job"}
              </Button>
            )}
          </div>
        </Card>
      )}

      <Button variant="ghost" onClick={() => navigate(-1)}>
        ← Back
      </Button>
    </div>
  );
}
