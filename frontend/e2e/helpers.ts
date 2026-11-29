import { expect, type Page } from '@playwright/test';

export async function openChat(page: Page) {
  await page.goto('/chat');
  await expect(page.getByTestId('notice-intro')).toBeVisible();
}

export async function send(page: Page, text: string) {
  const input = page.getByLabel('Type a message');
  await input.fill(text);
  await input.press('Enter');
}

export function lastIncoming(page: Page) {
  return page.getByTestId('bubble-in').last();
}

export async function triggerCampaign(page: Page, id: string) {
  await page.getByTestId(`trigger-${id}`).click();
  await expect(page.locator('[data-kind="campaign"]').last()).toBeVisible();
}

/** No horizontal page scroll (FR-043). */
export async function expectNoHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
}
