import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

/** Proxy to project_api (default port 8788) so `npm run dev` can call `/files` and `/file-graph` without CORS. */
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/files": { target: "http://127.0.0.1:8788", changeOrigin: true },
      "/file-graph": { target: "http://127.0.0.1:8788", changeOrigin: true },
      "/invalidate": { target: "http://127.0.0.1:8788", changeOrigin: true },
      "/health": { target: "http://127.0.0.1:8788", changeOrigin: true },
    },
  },
});
