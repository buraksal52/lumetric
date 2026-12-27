import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dashboard calls /api/*; in dev and preview that is forwarded to the FastAPI backend.
const proxy = {
  "/api": {
    target: process.env.API_URL ?? "http://127.0.0.1:8000",
    changeOrigin: true,
    rewrite: (p: string) => p.replace(/^\/api/, ""),
    // Optional shared token (backend API_TOKEN). Set it only in the shell that runs Vite; it stays server-side and is not bundled into the page.
    headers: process.env.API_TOKEN ? { Authorization: `Bearer ${process.env.API_TOKEN}` } : undefined,
  },
};

export default defineConfig({ plugins: [react()], server: { proxy }, preview: { proxy } });
