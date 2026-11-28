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
      },
      colors: {
        ink: {
          900: "#161824",
          700: "#374151",
          500: "#6B7280",
          400: "#9CA3AF",
        },
        brand: {
          50: "#F5F2FF",
          100: "#EBE4FF",
          400: "#A47EFB",
          500: "#8B5CF6",
          600: "#7B52F8",
        },
      },
      boxShadow: {
        glass: "0 10px 30px -8px rgba(96, 82, 168, 0.08)",
        "glass-hover": "0 16px 36px -8px rgba(96, 82, 168, 0.14)",
        nav: "0 14px 36px -6px rgba(88, 72, 160, 0.15)",
        "purple-glow": "0 10px 24px -4px rgba(132, 92, 246, 0.48)",
      },
    },
  },
  plugins: [],
};
export default config;
