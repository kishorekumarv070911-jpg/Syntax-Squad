import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const plugins = [react()]

const tailwindPackage = '@tailwindcss/vite'

try {
  const { default: tailwindcss } = await import(tailwindPackage)
  plugins.push(tailwindcss())
} catch (error) {
  if (
    error.code !== 'ERR_MODULE_NOT_FOUND' ||
    !error.message.includes(tailwindPackage)
  ) {
    throw error
  }
}

export default defineConfig({
  plugins,

  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,

    proxy: {
      '/phantom-api': {
        target: 'http://127.0.0.1:8002',
        changeOrigin: true,
        rewrite: (path) =>
          path.replace(/^\/phantom-api/, '/api'),
      },

      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },

      '/demo-security/status': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        rewrite: () => '/',
      },
    },
  },
})