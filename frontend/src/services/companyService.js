import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Company service — thin wrappers around /api/companies/*.
 */

export function getMyProfile() {
  return api.get(ENDPOINTS.COMPANIES.ME);
}

export function updateMyProfile(payload) {
  return api.put(ENDPOINTS.COMPANIES.ME, payload);
}

export function getDashboard() {
  return api.get(ENDPOINTS.COMPANIES.DASHBOARD);
}

export function getCompanyById(companyId) {
  return api.get(ENDPOINTS.COMPANIES.byId(companyId));
}

export function listCompanies(params = {}) {
  return api.get(ENDPOINTS.COMPANIES.BASE, { params });
}

export function verifyCompany(companyId, reason = "") {
  return api.post(ENDPOINTS.COMPANIES.verify(companyId), { reason });
}

export function unverifyCompany(companyId, reason = "") {
  return api.post(ENDPOINTS.COMPANIES.unverify(companyId), { reason });
}

export function activateCompany(companyId, reason = "") {
  return api.post(ENDPOINTS.COMPANIES.activate(companyId), { reason });
}

export function deactivateCompany(companyId, reason = "") {
  return api.post(ENDPOINTS.COMPANIES.deactivate(companyId), { reason });
}

