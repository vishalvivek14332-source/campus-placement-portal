import { createContext } from "react";

/**
 * Raw context object — kept in its own file (rather than alongside
 * AuthProvider in AuthContext.jsx) so that file only exports a
 * component, which keeps Vite's React Fast Refresh happy.
 */
export const AuthContext = createContext(undefined);
