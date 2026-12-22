/** @type {import('tailwindcss').Config} */
export default {
    content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
    theme: {
        extend: {
            colors: {
                // Text and lines: a neutral with a little of the accent in it
                ink: { DEFAULT: '#17211e', soft: '#4c5a55', line: '#d5ddd9', edge: '#84928c' },
                paper: { DEFAULT: '#ffffff', dim: '#f2f5f3', deep: '#e6ece9' },
                pine: { DEFAULT: '#0d5c4a', dark: '#08443a', soft: '#dcede6' },
                danger: { DEFAULT: '#a3271c', soft: '#fbeae7' },
                notice: { DEFAULT: '#6f4a00', soft: '#fbf0d6' },
            },
            keyframes: {
                working: {
                    from: { transform: 'translateX(-100%)' },
                    to: { transform: 'translateX(300%)' },
                },
            },
            animation: { working: 'working 1.8s cubic-bezier(0.4, 0, 0.2, 1) infinite' },
            fontFamily: {
                sans: ['"Hanken Grotesk Variable"', 'system-ui', 'sans-serif'],
            },
        },
    },
    plugins: [],
};
