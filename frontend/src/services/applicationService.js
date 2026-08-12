import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Application service — thin wrappers around /api/applications/*.
 */

export function listMyApplications(params = {}) {
  return api.get(ENDPOINTS.APPLICATIONS.STUDENT, { params });
}

export function searchApplications(params = {}) {
  return api.get(ENDPOINTS.APPLICATIONS.BASE, { params });
}


export function listCompanyApplications(params = {}) {
  return api.get(ENDPOINTS.APPLICATIONS.COMPANY, { params });
}

export function getApplicationById(applicationId) {
  return api.get(ENDPOINTS.APPLICATIONS.byId(applicationId));
}

export function applyToJob(payload) {
  return api.post(ENDPOINTS.APPLICATIONS.BASE, payload);
}

export function updateApplicationStatus(applicationId, payload) {
  return api.patch(ENDPOINTS.APPLICATIONS.byId(applicationId), payload);
}

export function withdrawApplication(applicationId) {
  return api.delete(ENDPOINTS.APPLICATIONS.byId(applicationId));
}

export function downloadOfferLetter(applicationId) {
  return api.get(`${ENDPOINTS.APPLICATIONS.byId(applicationId)}/offer-letter`, {
    responseType: "blob",
  });
}
