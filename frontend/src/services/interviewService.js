import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Interview service — thin wrappers around /api/interviews/*.
 */

export function scheduleInterview(payload) {
  return api.post(ENDPOINTS.INTERVIEWS.BASE, payload);
}

export function getInterviewById(interviewId) {
  return api.get(ENDPOINTS.INTERVIEWS.byId(interviewId));
}

export function updateInterview(interviewId, payload) {
  return api.put(ENDPOINTS.INTERVIEWS.byId(interviewId), payload);
}

export function cancelInterview(interviewId, reason) {
  return api.delete(ENDPOINTS.INTERVIEWS.byId(interviewId), {
    data: reason ? { cancelled_reason: reason } : undefined,
  });
}

export function completeInterview(interviewId) {
  return api.patch(ENDPOINTS.INTERVIEWS.complete(interviewId));
}

export function recordInterviewFeedback(interviewId, payload) {
  return api.patch(ENDPOINTS.INTERVIEWS.feedback(interviewId), payload);
}

export function listCompanyInterviews(params = {}) {
  return api.get(ENDPOINTS.INTERVIEWS.COMPANY, { params });
}

export function listStudentInterviews(params = {}) {
  return api.get(ENDPOINTS.INTERVIEWS.STUDENT, { params });
}

export function searchInterviews(params = {}) {
  return api.get(ENDPOINTS.INTERVIEWS.BASE, { params });
}
