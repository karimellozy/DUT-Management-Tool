import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const backendTarget = process.env.VITE_BACKEND_URL || 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: '0.0.0.0',
    allowedHosts: ['frontend', 'localhost', '127.0.0.1'],
    proxy: {
      '/api':    backendTarget,
      '/health': backendTarget,
    },
  },
})
