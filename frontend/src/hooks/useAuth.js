import { useContext } from "react";

import { AuthContext } from "../context/authContextObject";

/**
 * useAuth() — read the current session (user, role, isAuthenticated)
 * and auth actions (login, loginAdmin, logout).
 *
 * Must be used within an <AuthProvider> (mounted in App.jsx).
 */
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (ctx === undefined) {
    throw new Error("useAuth() must be used within an <AuthProvider>.");
  }
  return ctx;
}
