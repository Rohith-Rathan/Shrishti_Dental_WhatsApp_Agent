/** SC-011 / V19: layouts at 5 widths, no horizontal scroll, controls never overlap the chat. */
import { expect, test } from '@playwright/test';
import { expectNoHorizontalScroll, openChat } from './helpers';

const WIDTHS = [360, 390, 768, 1280, 1920];

function overlaps(a: { x: number; y: number; width: number; height: number }, b: typeof a) {
  return a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
}

for (const width of WIDTHS) {
  test(`layout at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: width < 768 ? 800 : 900 });
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expectNoHorizontalScroll(page);
    await page.screenshot({ path: testInfo.outputPath(`landing-${width}.png`), fullPage: true });

    await openChat(page);
    await expectNoHorizontalScroll(page);
    const list = await page.getByTestId('message-list').boundingBox();
    const composer = await page.getByLabel('Type a message').boundingBox();
    expect(list && composer).toBeTruthy();

    if (width >= 1024) {
      const panel = await page.getByTestId('simulation-panel').boundingBox();
      expect(panel).toBeTruthy();
      expect(overlaps(panel!, list!)).toBe(false);
      expect(overlaps(panel!, composer!)).toBe(false);
      expect(list!.width).toBeGreaterThanOrEqual(560);
    } else if (width >= 768) {
      await expect(page.getByRole('button', { name: 'Open demo campaigns' })).toBeVisible();
      await page.getByRole('button', { name: 'Open demo campaigns' }).click();
      const panel = await page.getByTestId('simulation-panel').boundingBox();
      const listAfter = await page.getByTestId('message-list').boundingBox();
      expect(overlaps(panel!, listAfter!)).toBe(false);
    } else {
      await page.getByRole('button', { name: 'Open demo campaigns' }).click();
      await expect(page.getByRole('dialog', { name: 'Campaign simulator' })).toBeVisible();
      const sheet = await page.getByTestId('campaign-sheet').boundingBox();
      expect(sheet!.height).toBeLessThanOrEqual(800 * 0.55 + 1);
      await page.getByLabel('Type a message').focus();
      await expect(page.getByRole('dialog')).toHaveCount(0);
    }
    await page.screenshot({ path: testInfo.outputPath(`chat-${width}.png`) });
  });
}
