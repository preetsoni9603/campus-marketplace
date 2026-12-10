import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ command }) => ({
  plugins: [react()],
  base: command === "build" && !process.env.VERCEL ? "/marketplace/" : "/",
  server: {
    port: 5173,
  },
}));
