import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  workers: 1,
  timeout: 180000,
  use: {
    baseURL: process.env['BANK_FRONTEND_URL'] ?? 'http://localhost:4200',
    viewport: { width: 1440, height: 1000 },
    trace: 'retain-on-failure'
  },
  reporter: [['list'], ['html', { open: 'never' }]]
});
