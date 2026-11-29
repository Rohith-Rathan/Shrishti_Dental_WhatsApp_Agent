/** Deployed smoke test (T117). Run: PLAYWRIGHT_BASE_URL=https://<frontend> API_URL=https://<backend>
 *  npx playwright test --project=smoke  — uses the real LLM (a few calls). */
import { expect, test } from '@playwright/test';
import { lastIncoming, openChat, send } from './helpers';

const API_URL = process.env.API_URL;

test('backend health is ok', async ({ request }) => {
  test.skip(!API_URL, 'API_URL not set');
  const response = await request.get(`${API_URL}/health`);
  expect(response.ok()).toBeTruthy();
  const body = await response.json();
  expect(body.status).toBe('ok');
  expect(body.knowledge.campaign_count).toBe(3);
});

test('deployed chat answers hours and shows a campaign', async ({ page }) => {
  test.skip(!process.env.PLAYWRIGHT_BASE_URL, 'PLAYWRIGHT_BASE_URL not set');
  test.setTimeout(120_000);
  await openChat(page);
  await send(page, 'When are you open?');
  await expect(lastIncoming(page)).toContainText(/Monday/i, { timeout: 60_000 });
  await page.getByTestId('trigger-teeth-whitening-festive-offer').click();
  await expect(page.getByTestId('reply-interested')).toBeVisible();
});
