// tailwind.config.js
// Explanation:
// - Tailwind configuration, scanning all JS/JSX files under src for class names.

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {},
  },
  plugins: [],
}
