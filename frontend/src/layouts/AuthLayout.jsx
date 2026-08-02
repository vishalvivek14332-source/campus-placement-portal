import { Outlet } from "react-router-dom";

/**
 * AuthLayout — wraps public, unauthenticated pages (login, register).
 * TODO: centered card shell, branding, background once UI is designed.
 */
export default function AuthLayout() {
  return (
    <div>
      <Outlet />
    </div>
  );
}
