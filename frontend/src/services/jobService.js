import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Job service — thin wrappers around /api/jobs/*.
 */

export function listJobs(params = {}) {
  return api.get(ENDPOINTS.JOBS.BASE, { params });
}

export function getJobById(jobId) {
  return api.get(ENDPOINTS.JOBS.byId(jobId));
}

export function createJob(payload) {
  return api.post(ENDPOINTS.JOBS.BASE, payload);
}

export function updateJob(jobId, payload) {
  return api.put(ENDPOINTS.JOBS.byId(jobId), payload);
}

export function deleteJob(jobId) {
  return api.delete(ENDPOINTS.JOBS.byId(jobId));
}
