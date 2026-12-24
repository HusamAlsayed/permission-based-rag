import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, import.meta.dirname, 'API_')
  // The browser only ever talks to its own origin, so the API needs no CORS setup.
  // In production the web server in front of the built files does the same.
  const proxy = { '/v1': { target: env.API_PROXY_TARGET ?? 'http://127.0.0.1:8000' } }

  return {
    plugins: [vue()],
    resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
    // Not 'localhost': that can mean IPv6 only, which dev container port forwarding misses.
    server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy },
    preview: { host: '127.0.0.1', port: 4173, strictPort: true, proxy },
    test: {
      environment: 'jsdom',
      include: ['src/**/*.test.ts'],
      setupFiles: ['src/test/setup.ts'],
      restoreMocks: true,
      coverage: { include: ['src/**/*.{ts,vue}'], exclude: ['src/test/**', 'src/api/schema.d.ts'] },
    },
  }
})
