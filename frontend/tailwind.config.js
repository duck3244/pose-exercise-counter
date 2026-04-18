/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        panel: "#1a1a1a",
        border: "#333",
        accent: "#22c55e",
      },
    },
  },
  plugins: [],
};
