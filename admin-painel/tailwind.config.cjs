module.exports = {
  content: [require("path").join(__dirname, "./index.html")],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eff6ff",
          100: "#dbeafe",
          200: "#bfdbfe",
          300: "#93c5fd",
          400: "#60a5fa",
          500: "#3b82f6",
          600: "#2563eb",
          700: "#1d4ed8",
          800: "#1e40af",
          900: "#1e3a8a",
          950: "#172554",
        },
        shell: {
          700: "#243b61",
          800: "#172846",
          900: "#0f1c33",
          950: "#0b1324",
        },
      },
    },
  },
  plugins: [],
}
