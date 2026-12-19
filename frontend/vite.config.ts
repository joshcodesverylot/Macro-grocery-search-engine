import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // GitHub Pages serves the site from /Macro-grocery-search-engine/, not from /.
  // CI sets VITE_BASE for that build; locally it stays "/" so `npm run dev` is unchanged.
  base: process.env.VITE_BASE ?? '/',
})
