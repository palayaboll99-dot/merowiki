import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const apiTarget = env.VITE_API_PROXY_TARGET || "http://127.0.0.1:8000";

  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: {
        "/api": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/user": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/knowledge": {
          target: apiTarget,
          changeOrigin: true,
          bypass: (request) => {
            if (!request.headers.accept?.includes("application/json")) {
              return request.url;
            }
          },
        },
        "/media": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/cms": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/documents": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/static": {
          target: apiTarget,
          changeOrigin: true,
        },
        "/ws": {
          target: apiTarget,
          changeOrigin: true,
          ws: true,
        },
      },
    },
  };
});
