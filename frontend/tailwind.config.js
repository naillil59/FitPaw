/** @type {import('tailwindcss').Config} */
const colors = require("./constants/colors");

module.exports = {
  darkMode: "class",
  content: ["./app/**/*.{js,jsx,ts,tsx}", "./components/**/*.{js,jsx,ts,tsx}"],
  presets: [require("nativewind/preset")],
  theme: {
    extend: {
      colors,
      fontFamily: {
        nunito: ["Nunito_600SemiBold"],
        "nunito-bold": ["Nunito_700Bold"],
      },
      fontSize: {
        small: ["15px", { lineHeight: "20px" }],
        body: ["20px", { lineHeight: "26px" }],
        header: ["25px", { lineHeight: "32px" }],
        title: ["30px", { lineHeight: "38px" }],
      },
    },
  },
  plugins: [],
};
