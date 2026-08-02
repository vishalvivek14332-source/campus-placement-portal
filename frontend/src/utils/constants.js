/**
 * App-wide constants.
 *
 * Kept dependency-free (no imports) so any module — services, context,
 * routes, components — can import from here without risk of circular
 * imports.
 */

// ---- User roles (mirrors backend UserRole enum) ----
export const ROLES = Object.freeze({
  ADMIN: "admin",
  STUDENT: "student",
  COMPANY: "company",
});

export const ALL_ROLES = Object.values(ROLES);

// ---- localStorage keys ----
export const STORAGE_KEYS = Object.freeze({
  ACCESS_TOKEN: "accessToken",
  REFRESH_TOKEN: "refreshToken",
  USER: "user",
});

// ---- Misc ----
export const DEFAULT_PAGE_SIZE = 20;
