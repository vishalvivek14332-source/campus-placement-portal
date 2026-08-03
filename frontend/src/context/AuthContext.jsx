import { useCallback, useEffect, useMemo, useState } from "react";

import * as authService from "../services/authService";
import { getAccessToken, getStoredUser, setSession, clearSession } from "../utils/storage";
import { AuthContext } from "./authContextObject";

/**
 * AuthProvider — holds the current session (user + role) and exposes
 * login/logout/register actions.
 *
 * Consume via the `useAuth()` hook (src/hooks/useAuth.js) rather than
 * importing AuthContext directly.
 */

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser());
  const [isLoading, setIsLoading] = useState(true);

  // On mount: if a token exists, verify/refresh the current user from
  // the API instead of trusting stale localStorage data indefinitely.
  useEffect(() => {
    const token = getAccessToken();
    if (!token) {
      setIsLoading(false);
      return;
    }

    authService
      .getCurrentUser()
      .then(({ data }) => {
        const payload = data?.data;
        const currentUser = payload?.user ?? (payload?.role ? payload : null);
        setUser(currentUser);
        if (currentUser) setSession({ user: currentUser });
      })
      .catch(() => {
        clearSession();
        setUser(null);
      })
      .finally(() => setIsLoading(false));
  }, []);

  const login = useCallback(async ({ email, password }) => {
    const { data } = await authService.login({ email, password });
    const payload = data?.data ?? {};
    setSession({
      accessToken: payload.access_token,
      refreshToken: payload.refresh_token,
      user: payload.user,
    });
    setUser(payload.user ?? null);
    return payload;
  }, []);

  const loginAdmin = useCallback(async ({ email, password }) => {
    const { data } = await authService.loginAdmin({ email, password });
    const payload = data?.data ?? {};
    setSession({
      accessToken: payload.access_token,
      refreshToken: payload.refresh_token,
      user: payload.user,
    });
    setUser(payload.user ?? null);
    return payload;
  }, []);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } finally {
      clearSession();
      setUser(null);
    }
  }, []);

  const value = useMemo(
    () => ({
      user,
      role: user?.role ?? null,
      isAuthenticated: Boolean(user),
      isLoading,
      login,
      loginAdmin,
      logout,
    }),
    [user, isLoading, login, loginAdmin, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
