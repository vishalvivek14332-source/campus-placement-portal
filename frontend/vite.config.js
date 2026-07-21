import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Forward /api requests to the Flask backend during local dev,
      // so the frontend can call relative paths like "/api/auth/login".
      "/api": {
        target: "http://localhost:5000",
        changeOrigin: true,
      },
    },
  },
});
