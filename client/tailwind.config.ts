import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./app/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        'custom-orange': '#ffa31a',
        'custom-orange-ink': '#9a4f00', // orange that passes 4.5:1 on white
        'custom-black': '#1b1b1b',
        paper: '#f4f4f1', // the printed directory: neutral, not cream
      },
      fontFamily: {
        sans: ['var(--font-archivo)', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
export default config;
