import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        ivory: "#F7F6F2",
        emeraldDeep: "#0F5C4D",
        emeraldDark: "#0A3F35",
        goldAccent: "#B68A35",
      },
    },
  },
  plugins: [],
};
export default config;
