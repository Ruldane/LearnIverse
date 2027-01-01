import { defineConfig } from '@playwright/test'

// The browser opens the public address, as a person does. Inside Docker, that address leads to the proxy.
const baseURL = process.env.BASE_URL ?? 'http://127.0.0.1:8080'

// They send files with one account, and the server takes one file at a time from one person.
const SEND_FILES = ['pages', 'corrections', 'search', 'reading', 'permission'].map(
  (name) => `**/${name}.spec.ts`,
)

export default defineConfig({
  testDir: 'tests/e2e',
  outputDir: '/tmp/test-results',
  forbidOnly: true,
  fullyParallel: true,
  workers: 4,
  projects: [
    { name: 'files', testMatch: SEND_FILES, workers: 1 },
    { name: 'rest', testIgnore: SEND_FILES },
  ],
  reporter: 'list',
  // Pictures of reference. Update them with the command of docs/design/worksheet.md, then look at them.
  snapshotPathTemplate: '{testDir}/references/{arg}{ext}',
  updateSnapshots: 'none',
  expect: { toHaveScreenshot: { maxDiffPixels: 50 } },
  use: {
    baseURL,
    locale: 'en-US',
    launchOptions: { args: [`--host-resolver-rules=MAP ${new URL(baseURL).host} edge:8080`] },
  },
})
