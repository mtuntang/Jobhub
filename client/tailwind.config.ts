import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'custom-orange': '#ffa31a',
        'custom-orange-ink': '#9a4f00', // orange that passes 4.5:1 on white
        'custom-gray': '#808080',
        'custom-dark-gray': '#292929',
        'custom-black': '#1b1b1b',
        'custom-white': '#ffffff',
        paper: '#f4f4f1', // the printed directory: neutral, not cream
      },
      fontFamily: {
        sans: ['var(--font-archivo)', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
export default config
