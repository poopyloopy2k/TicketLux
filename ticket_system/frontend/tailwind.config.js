/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#171923',
        muted: '#777B8A',
        brand: '#7357F6',
        'brand-dark': '#5B40D7',
        surface: '#F6F6FA',
      },
      boxShadow: {
        card: '0 14px 40px rgba(24, 24, 42, .07)',
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
