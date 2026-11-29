/** T-E2E-01..10: assignment journeys against the real backend in LLM_PROVIDER=fake mode. */
import { expect, test } from '@playwright/test';
import { lastIncoming, openChat, send, triggerCampaign } from './helpers';

const WHITENING = 'teeth-whitening-festive-offer';
const CAMP = 'free-dental-checkup-camp';

test('V1: floating button on the website opens the chat', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Transforming Your Smile');
  await page.getByTestId('whatsapp-fab').click();
  await expect(page).toHaveURL(/\/chat$/);
  await expect(page.getByRole('heading', { name: 'Srishti Dental Clinic' })).toBeVisible();
  await expect(page.getByLabel('Type a message')).toBeVisible();
});

test('V2/V4: grounded hours answer and no invented price', async ({ page }) => {
  await openChat(page);
  await send(page, 'When are you open?');
  await expect(lastIncoming(page)).toContainText('closed on Mondays');
  await send(page, 'How much is a root canal?');
  await expect(lastIncoming(page)).toContainText('explained after a consultation');
  await expect(lastIncoming(page)).not.toContainText('₹');
});

test('V7: all three campaigns appear with both reply buttons', async ({ page }) => {
  await openChat(page);
  for (const id of [CAMP, WHITENING, 'braces-aligners-consultation']) {
    await triggerCampaign(page, id);
    const message = page.locator('[data-kind="campaign"]').last();
    await expect(message.getByRole('button', { name: "I'm Interested" })).toBeEnabled();
    await expect(message.getByRole('button', { name: 'Not Interested' })).toBeEnabled();
  }
  await expect(page.locator('[data-kind="campaign"]')).toHaveCount(3);
});

test('V8 + V13: interested gives disclosed details, then buttons lock', async ({ page }) => {
  await openChat(page);
  await triggerCampaign(page, WHITENING);
  await page.getByTestId('reply-interested').click();
  await expect(lastIncoming(page)).toContainText('Teeth Whitening Festive Offer');
  await expect(lastIncoming(page)).toContainText('simulated demo offer');
  await expect(page.getByTestId('reply-interested')).toBeDisabled();
  await expect(page.getByTestId('reply-not_interested')).toBeDisabled();
  await expect(page.getByText("You replied: I'm Interested")).toBeVisible();
});

test('V10: follow-up uses the active campaign', async ({ page }) => {
  await openChat(page);
  await triggerCampaign(page, WHITENING);
  await page.getByTestId('reply-interested').click();
  await expect(lastIncoming(page)).toContainText('simulated demo offer');
  await send(page, "What's the price?");
  await expect(lastIncoming(page)).toContainText('Whitening');
  await expect(lastIncoming(page)).toContainText('simulated demo offer');
});

test('V12: not interested is polite and final', async ({ page }) => {
  await openChat(page);
  await triggerCampaign(page, CAMP);
  await page.getByTestId('reply-not_interested').click();
  await expect(lastIncoming(page)).toContainText("won't send you more about this offer");
  await send(page, 'Do you treat children?');
  await expect(page.getByTestId('bubble-in')).toHaveCount(3); // campaign + decline + answer
  await expect(lastIncoming(page)).not.toContainText('Check-up Camp');
});

test('V16: two sessions never share campaign context', async ({ browser }) => {
  const a = await (await browser.newContext()).newPage();
  const b = await (await browser.newContext()).newPage();
  await openChat(a);
  await triggerCampaign(a, WHITENING);
  await a.getByTestId('reply-interested').click();
  await expect(lastIncoming(a)).toContainText('simulated demo offer');
  await openChat(b);
  await send(b, "What's the price?");
  await expect(lastIncoming(b)).toContainText('explained after a consultation');
  await expect(lastIncoming(b)).not.toContainText('3000');
  await a.context().close();
  await b.context().close();
});

test('V17 + V18: refresh and deep link keep the conversation', async ({ page }) => {
  await openChat(page);
  await send(page, 'Where is the clinic?');
  await expect(lastIncoming(page)).toContainText('Madhapur');
  await page.reload();
  await expect(page.getByText('Where is the clinic?')).toBeVisible();
  await page.goto('/chat');
  await expect(page.getByText('Where is the clinic?')).toBeVisible();
  await page.goto('/unknown-path');
  await expect(page).toHaveURL(/\/$/);
});

test('V28: second tab shows the answer made in the first tab', async ({ context }) => {
  const one = await context.newPage();
  await openChat(one);
  await triggerCampaign(one, CAMP);
  const two = await context.newPage();
  await openChat(two);
  await expect(two.locator('[data-kind="campaign"]')).toHaveCount(1);
  await one.getByTestId('reply-interested').click();
  await expect(lastIncoming(one)).toContainText('Check-up Camp');
  // Tab two picks up the shared transcript (storage event) and locks its buttons.
  await two.bringToFront();
  await expect(two.getByTestId('reply-interested')).toHaveAttribute('aria-pressed', 'true');
  await expect(two.getByTestId('reply-not_interested')).toBeDisabled();
  await expect(lastIncoming(two)).toContainText('Check-up Camp');
});
