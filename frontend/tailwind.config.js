/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        woli: {
          primary: '#1E40AF',
          secondary: '#3B82F6',
          accent: '#10B981',
          dark: '#0F172A',
        }
      }
    },
  },
  plugins: [],
}
