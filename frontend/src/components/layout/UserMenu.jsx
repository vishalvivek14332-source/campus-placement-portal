import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES } from "../../utils/constants";
import { ROUTE_PATHS } from "../../utils/routePaths";

const PROFILE_PATH_BY_ROLE = {
  [ROLES.STUDENT]: ROUTE_PATHS.STUDENT_PROFILE,
  [ROLES.COMPANY]: ROUTE_PATHS.COMPANY_PROFILE,
  // Admin has no dedicated profile page in the current route table.
};

function formatRole(role) {
  if (!role) return "";
  return role.charAt(0).toUpperCase() + role.slice(1);
}

function initials(user) {
  const first = user?.first_name?.[0] ?? "";
  const last = user?.last_name?.[0] ?? "";
  return (first + last).toUpperCase() || "?";
}

/**
 * UserMenu — avatar button that opens a dropdown showing the user's
 * name, role, a profile link (when the role has one), and logout.
 */
export default function UserMenu() {
  const { user, role, logout } = useAuth();
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef(null);

  useEffect(() => {
    function handleClickOutside(event) {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleLogout = async () => {
    setIsOpen(false);
    await logout();
    navigate(ROUTE_PATHS.LOGIN, { replace: true });
  };

  const profilePath = PROFILE_PATH_BY_ROLE[role];

  return (
    <div className="relative" ref={containerRef}>
      <button
        type="button"
        onClick={() => setIsOpen((o) => !o)}
        className="flex items-center gap-2 rounded-full focus:outline-none focus:ring-2 focus:ring-indigo-500"
        aria-haspopup="menu"
        aria-expanded={isOpen}
      >
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-600 text-xs font-semibold text-white">
          {initials(user)}
        </span>
      </button>

      {isOpen && (
        <div
          role="menu"
          className="absolute right-0 z-50 mt-2 w-56 rounded-md border border-gray-200 bg-white py-1 shadow-lg"
        >
          <div className="border-b border-gray-100 px-4 py-3">
            <p className="text-sm font-medium text-gray-900">
              {user?.first_name} {user?.last_name}
            </p>
            <p className="mt-0.5 text-xs text-gray-500">{formatRole(role)}</p>
          </div>

          {profilePath && (
            <Link
              to={profilePath}
              onClick={() => setIsOpen(false)}
              className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
              role="menuitem"
            >
              Profile
            </Link>
          )}

          <button
            type="button"
            onClick={handleLogout}
            className="block w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-gray-50"
            role="menuitem"
          >
            Logout
          </button>
        </div>
      )}
    </div>
  );
}
