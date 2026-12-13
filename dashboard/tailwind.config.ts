import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "var(--bg)",
        "bg-2": "var(--bg-2)",
        panel: "var(--panel)",
        "panel-2": "var(--panel-2)",
        line: "var(--border)",
        "line-strong": "var(--border-strong)",
        ink: "var(--text)",
        muted: "var(--muted)",
        "muted-2": "var(--muted-2)",
        allow: "#3FB950",
        block: "#F85149",
        amber: "#D29922",
        teal: "#2DD4BF",
      },
      fontFamily: {
        mono: ["var(--font-data)"],
        display: ["var(--font-display)"],
      },
      keyframes: {
        blink: {
          "0%,100%": { opacity: "1" },
          "50%": { opacity: "0.2" },
        },
        pulseBlock: {
          "0%": { backgroundColor: "rgba(248,81,73,0.0)", boxShadow: "inset 2px 0 0 rgba(248,81,73,0)" },
          "12%": { backgroundColor: "rgba(248,81,73,0.16)", boxShadow: "inset 2px 0 0 rgba(248,81,73,1)" },
          "100%": { backgroundColor: "rgba(248,81,73,0.0)", boxShadow: "inset 2px 0 0 rgba(248,81,73,0.0)" },
        },
        scan: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" },
        },
      },
      animation: {
        blink: "blink 1.5s ease-in-out infinite",
        "pulse-block": "pulseBlock 1.4s ease-out 1",
        scan: "scan 6s linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;
