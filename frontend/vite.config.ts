import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/oauth": "http://localhost:8000",
      "/admin": "http://localhost:8000",
      "/accounts": "http://localhost:8000",
      "/media": "http://localhost:8000",
    },
  },
});
