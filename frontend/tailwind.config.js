/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'bg-primary': '#0a0e14',
        'bg-card': '#111820',
        'bg-elevated': '#161f2c',
        'border-subtle': '#1f2d3d',
        'accent-green': '#00ff9f',
        'accent-cyan': '#00b8d4',
        'text-primary': '#e6edf3',
        'text-muted': '#8b949e',
        'danger': '#ef4444',
        'warning': '#f59e0b',
        'success': '#22c55e',
      },
      fontFamily: {
        mono: ['"JetBrains Mono"', '"Fira Code"', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'glow-green': '0 0 20px rgba(0, 255, 159, 0.1)',
        'glow-green-strong': '0 0 30px rgba(0, 255, 159, 0.2)',
      },
    },
  },
  plugins: [],
}