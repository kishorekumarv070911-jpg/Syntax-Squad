import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const plugins = [react()]

try {
  const { default: tailwindcss } = await import('@tailwindcss/vite')
  plugins.push(tailwindcss())
} catch (error) {
  if (error.code !== 'ERR_MODULE_NOT_FOUND') throw error
}

const proxy = {
  '/phantom-api': {
    target: 'http://127.0.0.1:8003',
    changeOrigin: true,
    rewrite: path => path.replace(/^\/phantom-api/, '/api')
  },
  '/api/v1/health': {
    target: 'http://127.0.0.1:8010'
  },
  '/api/v1/specification': {
    target: 'http://127.0.0.1:8010'
  },
  '/api': {
    target: 'http://127.0.0.1:8003'
  },
  '/demo-security/status': {
    target: 'http://127.0.0.1:8003',
    rewrite: () => '/'
  }
}

export default defineConfig({
  plugins,
  server: { proxy },
  preview: { proxy }
})
