import axios from "axios";

/**
 * Centralized Axios instance for all API calls.
 *
 * - baseURL comes from VITE_API_BASE_URL (see .env.example).
 * - Attaches the JWT access token (if present) to every request.
 * - Redirects to /login on a 401 response, clearing stale tokens.
 *
 * Usage:
 *   import api from "../api/axios";
 *   const { data } = await api.get("/students/me");
 */

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  headers: {
    "Content-Type": "application/json",
  },
});

// ---- Request interceptor: attach access token ----
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("accessToken");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ---- Response interceptor: handle expired/invalid sessions ----
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem("accessToken");
      localStorage.removeItem("refreshToken");
      if (typeof window !== "undefined" && window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export default api;
