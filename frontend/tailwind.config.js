/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        seyonic: {
          bg: '#080D18',
          sidebar: '#0A1020',
          surface: '#0D1422',
          card: '#111B2B',
          elevated: '#172337',
          border: '#1E2D44',
          text: '#F8FAFC',
          muted: '#94A3B8',
          accent: '#7C83FF',
          critical: '#EF4444',
          high: '#F97316',
          medium: '#FACC15',
          low: '#38BDF8',
          healthy: '#22C55E',
          unknown: '#64748B',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
    },
  },
  plugins: [],
};
