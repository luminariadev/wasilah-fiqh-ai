import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-jakarta)", "-apple-system", "BlinkMacSystemFont", "sans-serif"],
        serif: ["var(--font-jakarta)", "-apple-system", "BlinkMacSystemFont", "sans-serif"],
        mono: ["var(--font-jakarta)", "-apple-system", "BlinkMacSystemFont", "sans-serif"],
        arabic: ['"LPMQ Isep Misbah"', '"Traditional Arabic"', "serif"],
      },
      colors: {
        ink: {
          900: "#0F172A",
          700: "#334155",
          600: "#475569",
          500: "#64748B",
          400: "#94A3B8",
        },
        brand: {
          50: "#EFF6FF",
          100: "#DBEAFE",
          200: "#BFDBFE",
          300: "#93C5FD",
          400: "#3B82F6",
          500: "#2563EB",
          600: "#1D4ED8",
          700: "#1E40AF",
          900: "#0B2C6F",
        },
      },
      boxShadow: {
        glass: "0 10px 30px -10px rgba(15, 23, 42, 0.08)",
        "glass-hover": "0 16px 36px -10px rgba(29, 78, 216, 0.14)",
        nav: "0 14px 36px -8px rgba(15, 23, 42, 0.10)",
        "blue-glow": "0 10px 24px -6px rgba(37, 99, 235, 0.35)",
      },
    },
  },
  plugins: [],
};
export default config;
