/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'bg-primary': '#0B1118',
        'bg-surface': '#111B23',
        'bg-elevated': '#16212B',
        'bg-hover': '#1A2733',
        'border-subtle': '#1D2A35',
        'border-strong': '#2A3A48',
        'accent': '#24E6AC',
        'accent-hover': '#1FCF9A',
        'accent-cyan': '#38BDF8',
        'danger': '#FF6268',
        'warning': '#F2B84B',
        'success': '#34D399',
        'text-primary': '#E6EDF3',
        'text-muted': '#8B98A5',
        'text-dim': '#5A6B7C',
        'accent': '#24E6AC',
        // ... rest of colors
        'bg-card': '#111B23',       // legacy alias (Phase 1)
        'accent-green': '#24E6AC',  // legacy alias (Phase 1)
      },
      fontFamily: {
        mono: ['"JetBrains Mono"', '"Fira Code"', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'glow-accent': '0 0 20px rgba(36, 230, 172, 0.12)',
        'glow-accent-strong': '0 0 30px rgba(36, 230, 172, 0.22)',
        'card': '0 1px 2px rgba(0, 0, 0, 0.4), 0 4px 12px rgba(0, 0, 0, 0.25)',
      },
      transitionDuration: {
        '150': '150ms',
        '250': '250ms',
      },
    },
  },
  plugins: [],
}