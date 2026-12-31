import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: 'tests/e2e',
  outputDir: '/tmp/test-results',
  forbidOnly: true,
  fullyParallel: true,
  workers: 4,
  reporter: 'list',
  use: { baseURL: process.env.BASE_URL ?? 'http://edge:8080', locale: 'en-US' },
})
