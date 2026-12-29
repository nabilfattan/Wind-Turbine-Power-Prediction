import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const proxy = { '/api/predict': 'http://127.0.0.1:8765' }

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'emit-robots-txt',
      apply: 'build',
      generateBundle() {
        this.emitFile({
          type: 'asset',
          fileName: 'robots.txt',
          source: 'User-agent: *\nAllow: /\n',
        })
      },
    },
  ],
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
        '**/research/data/T1.csv',
        '**/research/.local/**',
        '**/research/.venv/**',
        '**/*.joblib',
        '**/*.bin',
      ],
    },
  },
  preview: { proxy },
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            { name: 'three-core', test: /[\\/]three[\\/]build[\\/]three\.core\.js$/ },
            { name: 'zrender', test: /[\\/]zrender[\\/]/ },
          ],
        },
      },
    },
  },
})
