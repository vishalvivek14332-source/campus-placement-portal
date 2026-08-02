import api from "../api/axios";
import { ENDPOINTS } from "../api/endpoints";

/**
 * Notification service — thin wrappers around /api/notifications/*.
 */

export function listMyNotifications(params = {}) {
  return api.get(ENDPOINTS.NOTIFICATIONS.BASE, { params });
}

export function getNotificationById(notificationId) {
  return api.get(ENDPOINTS.NOTIFICATIONS.byId(notificationId));
}

export function markAsRead(notificationId) {
  return api.patch(ENDPOINTS.NOTIFICATIONS.read(notificationId));
}

export function markAllAsRead() {
  return api.patch(ENDPOINTS.NOTIFICATIONS.READ_ALL);
}

export function deleteNotification(notificationId) {
  return api.delete(ENDPOINTS.NOTIFICATIONS.byId(notificationId));
}

export function searchNotifications(params = {}) {
  return api.get(ENDPOINTS.NOTIFICATIONS.ADMIN_SEARCH, { params });
}
