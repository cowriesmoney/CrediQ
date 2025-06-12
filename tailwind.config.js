/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./static/*.html",
    "./static/*.js"
  ],
  theme: {
    extend: {
      colors: {
        'crediq-blue': '#1e40af',
        'crediq-green': '#10b981',
        'crediq-orange': '#f59e0b',
        'crediq-red': '#ef4444'
      },
      animation: {
        'bounce-slow': 'bounce 2s infinite',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite'
      }
    },
  },
  plugins: [],
}