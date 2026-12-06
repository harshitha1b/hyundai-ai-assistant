/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        hyundai: {
          navy: "#002C5F",
          blue: "#00AAD2",
          sky: "#E6F4FA",
          slate: "#1C2434",
        },
      },
    },
  },
  plugins: [],
}
