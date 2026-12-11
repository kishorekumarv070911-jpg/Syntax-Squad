import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const proxy = {
  '/phantom-api': {
    target: 'http://127.0.0.1:8002',
    changeOrigin: true,
    rewrite: path => path.replace(/^\/phantom-api/, '/api')
  },
  '/api/v1/health': {
    target: 'http://127.0.0.1:8010',
    changeOrigin: true
  },
  '/api/v1/specification': {
    target: 'http://127.0.0.1:8010',
    changeOrigin: true
  },
  '/api': {
    target: 'http://127.0.0.1:8002',
    changeOrigin: true
  },
  '/demo-security/status': {
    target: 'http://127.0.0.1:8002',
    changeOrigin: true,
    rewrite: () => '/'
  }
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy
  },
  preview: {
    host: '127.0.0.1',
    port: 4174,
    proxy
  }
})
