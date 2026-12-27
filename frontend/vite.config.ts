import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dashboard calls /api/*; in dev and preview that is forwarded to the FastAPI backend.
const proxy = {
  "/api": {
    target: process.env.API_URL ?? "http://127.0.0.1:8000",
    changeOrigin: true,
    rewrite: (p: string) => p.replace(/^\/api/, ""),
  },
};

export default defineConfig({ plugins: [react()], server: { proxy }, preview: { proxy } });
