import { Routes, Route } from "react-router-dom";

/**
 * Root application component.
 *
 * This is project-setup scaffolding only — no feature pages/routes yet.
 * Once pages exist (e.g. Login, Dashboard, JobListings), wire them up like:
 *
 *   <Routes>
 *     <Route path="/" element={<HomePage />} />
 *     <Route path="/login" element={<LoginPage />} />
 *     <Route path="/dashboard" element={<DashboardPage />} />
 *   </Routes>
 */
function App() {
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900 flex items-center justify-center">
      <Routes>
        <Route
          path="/"
          element={
            <div className="text-center p-8">
              <h1 className="text-2xl font-semibold">
                Campus Placement Portal
              </h1>
              <p className="mt-2 text-gray-500">
                Project scaffolding is ready. Feature pages coming next.
              </p>
            </div>
          }
        />
      </Routes>
    </div>
  );
}

export default App;
