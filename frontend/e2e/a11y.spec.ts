/** SC-011 / V20: axe has no critical or serious violations; keyboard-only journey works. */
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { lastIncoming } from './helpers';

for (const path of ['/', '/chat']) {
  test(`axe: ${path}`, async ({ page }) => {
    await page.goto(path);
    await page.waitForLoadState('networkidle');
    if (path === '/chat')
      await expect(page.getByTestId('trigger-free-dental-checkup-camp')).toBeVisible();
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
      .analyze();
    const serious = results.violations.filter(
      (v) => v.impact === 'critical' || v.impact === 'serious',
    );
    expect(
      serious.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`),
    ).toEqual([]);
  });
}

test('keyboard-only journey (V20)', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await page.getByTestId('whatsapp-fab').focus();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/chat$/);

  await page.getByLabel('Type a message').focus();
  await page.keyboard.type('Where is the clinic?');
  await page.keyboard.press('Enter');
  await expect(lastIncoming(page)).toContainText('Madhapur');

  const trigger = page.getByTestId('trigger-teeth-whitening-festive-offer');
  await trigger.focus();
  await page.keyboard.press('Enter');
  const interested = page.getByTestId('reply-interested');
  await expect(interested).toBeVisible();
  await interested.focus();
  await expect(interested).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(interested).toHaveAttribute('aria-pressed', 'true');
});
