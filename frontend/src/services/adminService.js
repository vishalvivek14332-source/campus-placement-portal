import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Admin service — API requests for administrative analytics and management.
 */

export function getAdminStats() {
  return api.get(ENDPOINTS.ADMIN.STATS);
}
