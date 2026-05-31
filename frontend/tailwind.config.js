
/** @type {import('tailwindcss').Config} */ 
export default { 
  content: [ 
    './index.html', 
    './src/**/*.{js,jsx,ts,tsx}', 
  ], 
  theme: { 
    extend: { 
      colors: { 
        primary: { 
          50:  '#eff6ff', 
          100: '#dbeafe', 
          200: '#bfdbfe', 
          300: '#93c5fd', 
          400: '#60a5fa', 
          500: '#3b82f6', 
          600: '#2563eb', 
          700: '#1d4ed8', 
          800: '#1e40af', 
          900: '#1e3a8a', 
          950: '#172554', 
        }, 
        ivs: { 
          dark:   '#1A3C6E', 
          medium: '#2E75B6', 
          light:  '#E8F0FB', 
        }, 
      }, 
      fontFamily: { 
        sans: ['Inter', 'Segoe UI', 'Arial', 'sans-serif'], 
        mono: ['JetBrains Mono', 'Courier New', 'monospace'], 
      }, 
      borderRadius: { 
        xl:  '12px', 
        '2xl': '16px', 
        '3xl': '24px', 
      }, 
      boxShadow: { 
        card:   '0 2px 12px rgba(0,0,0,0.08)', 
        modal:  '0 20px 60px rgba(0,0,0,0.2)', 
        button: '0 2px 8px rgba(29,78,216,0.35)', 
      }, 
      animation: { 
        'fade-in':    'fadeIn 0.3s ease-in-out', 
        'slide-up':   'slideUp 0.4s ease-out', 
        'pulse-slow': 'pulse 3s ease-in-out infinite', 
        'spin-slow':  'spin 2s linear infinite', 
      }, 
      screens: { 
        xs: '375px', 
      }, 
    }, 
  }, 
  plugins: [], 
}