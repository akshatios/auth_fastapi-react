// vite.config.js
// Explanation:
// - Vite configuration for React app. Sets up server host and port for dev.
// - We enable strictPort to always run on 5173 (to match backend CORS env default).

import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: 'localhost',
    port: 5173,
    strictPort: true
  }
})
