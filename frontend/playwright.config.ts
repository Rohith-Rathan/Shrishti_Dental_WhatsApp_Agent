import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';

/**
 * E2E runs against a local backend started with LLM_PROVIDER=fake (no API credits, R13).
 * The `smoke` project instead targets deployed URLs: PLAYWRIGHT_BASE_URL + API_URL.
 */
const isSmoke = process.argv.includes('--project=smoke') || process.env.E2E_SMOKE === '1';
const backendDir = path.resolve(import.meta.dirname, '..', 'backend');
const python =
  process.env.PYTHON ??
  path.join(
    backendDir,
    '.venv',
    process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
  );
const API_PORT = 8765;
const WEB_PORT = 5174;

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  expect: { timeout: 10_000 },
  fullyParallel: true,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: isSmoke ? process.env.PLAYWRIGHT_BASE_URL : `http://localhost:${WEB_PORT}`,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      testIgnore: ['**/smoke.spec.ts', '**/mobile.spec.ts'],
      use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } },
    },
    {
      name: 'mobile',
      testMatch: ['**/mobile.spec.ts'],
      use: { ...devices['Pixel 7'] },
    },
    {
      name: 'smoke',
      testMatch: ['**/smoke.spec.ts'],
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: isSmoke
    ? undefined
    : [
        {
          command: `"${python}" -m uvicorn app.main:app --port ${API_PORT} --workers 1`,
          cwd: backendDir,
          url: `http://localhost:${API_PORT}/health`,
          reuseExistingServer: !process.env.CI,
          timeout: 60_000,
          env: {
            LLM_PROVIDER: 'fake',
            APP_ENV: 'test',
            ALLOWED_ORIGINS: `http://localhost:${WEB_PORT}`,
            RATE_LIMIT_PER_MINUTE: '300',
            LOG_LEVEL: 'WARNING',
          },
        },
        {
          command: `npx vite --port ${WEB_PORT} --strictPort --bypass-lock`,
          url: `http://localhost:${WEB_PORT}`,
          reuseExistingServer: !process.env.CI,
          timeout: 60_000,
          env: { VITE_API_BASE_URL: `http://localhost:${API_PORT}` },
        },
      ],
});
