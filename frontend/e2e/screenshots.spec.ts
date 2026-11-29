/** Visual review + README screenshots (T125). Set CAPTURE_DOCS=1 to write into docs/screenshots. */
import { expect, test, type Page } from '@playwright/test';
import path from 'node:path';
import { lastIncoming, openChat, send, triggerCampaign } from './helpers';

const docsDir = path.resolve(import.meta.dirname, '..', '..', 'docs', 'screenshots');
const target = (name: string, outputPath: (n: string) => string) =>
  process.env.CAPTURE_DOCS ? path.join(docsDir, name) : outputPath(name);

async function conversation(page: Page) {
  await openChat(page);
  await send(page, 'When are you open?');
  await expect(lastIncoming(page)).toContainText('Mondays');
}

test('desktop conversation with campaign', async ({ page }, info) => {
  await page.setViewportSize({ width: 1366, height: 860 });
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await page.screenshot({ path: target('01-landing-desktop.png', info.outputPath.bind(info)) });
  await conversation(page);
  await triggerCampaign(page, 'teeth-whitening-festive-offer');
  await page.screenshot({
    path: target('02-campaign-sent-desktop.png', info.outputPath.bind(info)),
  });
  await page.getByTestId('reply-interested').click();
  await expect(lastIncoming(page)).toContainText('simulated demo offer');
  await page.screenshot({ path: target('03-interested-desktop.png', info.outputPath.bind(info)) });
  await triggerCampaign(page, 'free-dental-checkup-camp');
  await page.locator('[data-kind="campaign"]').last().getByTestId('reply-not_interested').click();
  await expect(lastIncoming(page)).toContainText("won't send you more");
  await page.screenshot({
    path: target('04-not-interested-desktop.png', info.outputPath.bind(info)),
  });
});

test('mobile conversation and sheet', async ({ page }, info) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await conversation(page);
  await page.getByRole('button', { name: 'Open demo campaigns' }).click();
  await expect(page.getByTestId('trigger-braces-aligners-consultation')).toBeVisible();
  await page.screenshot({ path: target('05-mobile-sheet.png', info.outputPath.bind(info)) });
  await page.getByTestId('trigger-braces-aligners-consultation').click();
  await page.getByTestId('reply-interested').click();
  await expect(lastIncoming(page)).toContainText('simulated demo offer');
  await page.screenshot({ path: target('06-mobile-chat.png', info.outputPath.bind(info)) });
});
