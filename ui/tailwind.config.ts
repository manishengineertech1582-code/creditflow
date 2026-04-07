import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}", "./tests/frontend/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0B0F14",
        panel: "#121821",
        shell: "#0E141C",
        border: "#1E293B",
        ink: "#E5E7EB",
        muted: "#94A3B8",
        primary: "#2563EB",
        success: "#10B981",
        warning: "#F59E0B",
        risk: "#EF4444",
      },
      fontFamily: {
        sans: ["IBM Plex Sans", "Segoe UI", "Arial", "sans-serif"],
        mono: ["IBM Plex Mono", "Cascadia Code", "Consolas", "monospace"],
      },
      boxShadow: {
        panel: "0 18px 40px rgba(2, 6, 23, 0.35)",
      },
      gridTemplateColumns: {
        analyst: "240px minmax(0, 1fr)",
        memo: "minmax(0, 1.55fr) minmax(360px, 0.85fr)",
      },
    },
  },
  plugins: [],
};

export default config;
