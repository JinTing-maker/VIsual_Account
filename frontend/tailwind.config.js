/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: '#3B82F6',    // 资产蓝色
        secondary: '#EF4444',  // 负债红色
        accent: '#10B981',     // 权益绿色
      }
    },
  },
  plugins: [],
}