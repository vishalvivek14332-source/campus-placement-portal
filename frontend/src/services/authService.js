import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Auth service — thin wrappers around /api/auth/*.
 * Components/context call these instead of using `api` directly.
 */

export function login({ email, password }) {
  return api.post(ENDPOINTS.AUTH.LOGIN, { email, password });
}

export function loginAdmin({ email, password }) {
  return api.post(ENDPOINTS.AUTH.LOGIN_ADMIN, { email, password });
}

export function registerStudent(payload) {
  return api.post(ENDPOINTS.AUTH.REGISTER_STUDENT, payload);
}

export function registerCompany(payload) {
  return api.post(ENDPOINTS.AUTH.REGISTER_COMPANY, payload);
}

export function refreshAccessToken() {
  return api.post(ENDPOINTS.AUTH.REFRESH);
}

export function logout() {
  return api.post(ENDPOINTS.AUTH.LOGOUT);
}

export function getCurrentUser() {
  return api.get(ENDPOINTS.AUTH.ME);
}

export function changePassword(payload) {
  return api.post(ENDPOINTS.AUTH.CHANGE_PASSWORD, payload);
}
