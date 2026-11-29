/** Mobile journey (Pixel 7): full-screen chat, campaign via the bottom sheet. */
import { expect, test } from '@playwright/test';
import { expectNoHorizontalScroll, lastIncoming, openChat } from './helpers';

test('mobile: sheet triggers a campaign and closes; chat stays primary', async ({ page }) => {
  await openChat(page);
  await expectNoHorizontalScroll(page);
  await expect(page.getByTestId('simulation-panel')).toHaveCount(0);
  await page.getByRole('button', { name: 'Open demo campaigns' }).click();
  await page.getByTestId('trigger-braces-aligners-consultation').click();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await page.getByTestId('reply-interested').click();
  await expect(lastIncoming(page)).toContainText('Braces and Aligners Consultation');
  await expect(lastIncoming(page)).toContainText('simulated demo offer');
});
