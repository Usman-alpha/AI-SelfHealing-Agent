// @ts-check
const { defineConfig, devices } = require('@playwright/test');

/**
 * Playwright config for the Self-Healing Agent demo (Node.js edition).
 * Tests run against the Python demo app server on port 8765.
 */
module.exports = defineConfig({
  testDir: './',
  timeout: 15000,
  retries: 0,
  reporter: [
    ['line'],
    ['json', { outputFile: 'pw-report.json' }],
  ],
  use: {
    baseURL: 'http://localhost:8765',
    headless: true,
    viewport: { width: 1280, height: 720 },
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
