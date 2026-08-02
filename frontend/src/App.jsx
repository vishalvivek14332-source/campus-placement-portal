import { AuthProvider } from "./context/AuthContext";
import AppRoutes from "./routes/AppRoutes";

/**
 * Root application component.
 *
 * Wraps the route tree in <AuthProvider> so every route (and the
 * ProtectedRoute / RoleBasedRoute guards) has access to the current
 * session via useAuth(). BrowserRouter itself is mounted in main.jsx.
 *
 * No page UI is implemented here — see routes/AppRoutes.jsx for the
 * full route table and src/pages/** for the placeholder pages it
 * renders.
 */
function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}

export default App;
