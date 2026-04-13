/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-body)", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
        display: ["var(--font-display)", "sans-serif"],
      },
      colors: {
        surface: {
          DEFAULT: "#0f0f11",
          raised: "#161619",
          overlay: "#1e1e23",
          border: "#2a2a32",
        },
        accent: {
          DEFAULT: "#6ee7b7",
          dim: "#34d399",
          muted: "rgba(110,231,183,0.12)",
        },
        danger: "#f87171",
        warning: "#fbbf24",
        info: "#60a5fa",
      },
      boxShadow: {
        glow: "0 0 24px rgba(110,231,183,0.15)",
        "glow-sm": "0 0 12px rgba(110,231,183,0.10)",
      },
    },
  },
  plugins: [],
};
