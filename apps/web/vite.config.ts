import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  build: {
    // The content security policy refuses data: URLs, so nothing is inlined.
    assetsInlineLimit: 0,
  },
  test: {
    environment: 'jsdom',
    include: ['tests/{component,boundaries,renderer}/**/*.test.{ts,tsx}'],
    setupFiles: './tests/setup.ts',
    testTimeout: 15_000,
    unstubGlobals: true,
    fsModuleCache: false,
  },
})
