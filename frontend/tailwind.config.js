/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: ["./app/**/*.{js,jsx,ts,tsx}", "./components/**/*.{js,jsx,ts,tsx}"],
  presets: [require("nativewind/preset")],
  theme: {
    extend: {
      colors: {
        ivory: "#FEF9F1",        
        nav: "#F6EFD9",                 
        butter: "#FEE098",
        blush: "#FBCECD",
        stone: {
          dark: "#8A8A8A",
          light: "#F2F2F2",
          pink: "#F3ECEA",
        },
        mint: {
          dark: "#60A676",
          light: "#D7E8CE",
        },
      },
      fontFamily: {
        nunito: ["Nunito_600SemiBold"],
        "nunito-bold": ["Nunito_700Bold"],
      },
    },
  },
  plugins: [],
};
