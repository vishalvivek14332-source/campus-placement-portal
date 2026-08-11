import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Admin service — API requests for administrative analytics and management.
 */

export function getAdminStats() {
  return api.get(ENDPOINTS.ADMIN.STATS);
}

export function exportAdminData(recordType) {
  return api.get(`/admin/export/${recordType}`, {
    responseType: "blob",
  });
}
