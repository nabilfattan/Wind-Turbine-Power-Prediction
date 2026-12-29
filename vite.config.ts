import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const proxy = { '/api/predict': 'http://127.0.0.1:8765' }

export default defineConfig({
  plugins: [react()],
  // Impor aset secara eksplisit agar tabel lama di public tidak disajikan atau disalin.
  publicDir: false,
  server: {
    proxy,
    fs: {
      deny: [
        '.env',
        '.env.*',
        '*.{crt,pem}',
        '**/.git/**',
        '**/api/model/**',
        '**/*.joblib',
        '**/*.bin',
      ],
    },
  },
  preview: { proxy },
})
