import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Student service — thin wrappers around /api/students/*.
 */

export function getMyProfile() {
  return api.get(ENDPOINTS.STUDENTS.ME);
}

export function updateMyProfile(payload) {
  return api.put(ENDPOINTS.STUDENTS.ME, payload);
}

export function getStudentById(studentId) {
  return api.get(ENDPOINTS.STUDENTS.byId(studentId));
}

export function listStudents(params = {}) {
  return api.get(ENDPOINTS.STUDENTS.BASE, { params });
}
