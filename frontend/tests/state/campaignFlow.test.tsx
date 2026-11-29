import { screen, waitFor, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import type { ChatRequest } from '../../src/api/types';
import { API, chatReply, errorResponse } from '../msw/handlers';
import { server } from '../msw/server';
import { renderApp } from '../utils';

async function sendWhitening(user: ReturnType<typeof renderApp>['user']) {
  await user.click(await screen.findByTestId('trigger-teeth-whitening-festive-offer'));
  return screen.findByText(/Get ready for a brighter smile/);
}

describe('campaign flow (US2)', () => {
  it('renders campaigns from the API and delivers one into the chat with two buttons', async () => {
    const { user } = renderApp();
    const panel = await screen.findByTestId('simulation-panel');
    expect(within(panel).getByText('Free Dental Check-up Camp')).toBeInTheDocument();
    expect(within(panel).getByText('Braces and Aligners Consultation')).toBeInTheDocument();
    expect(within(panel).getByText(/fictional demo data/)).toBeInTheDocument();
    await sendWhitening(user);
    const bubble = screen
      .getByText(/Get ready for a brighter smile/)
      .closest('[data-kind="campaign"]')!;
    expect(
      within(bubble as HTMLElement).getByText(/Demo campaign · Teeth Whitening Festive Offer/),
    ).toBeInTheDocument();
    expect(
      within(bubble as HTMLElement).getByRole('button', { name: /I'm Interested/ }),
    ).toBeEnabled();
    expect(
      within(bubble as HTMLElement).getByRole('button', { name: /Not Interested/ }),
    ).toBeEnabled();
  });

  it('locks both buttons after a tap and shows the selection (FR-008)', async () => {
    const { user } = renderApp();
    await sendWhitening(user);
    await user.click(screen.getByTestId('reply-interested'));
    expect(await screen.findByText(/Thanks for your interest!/)).toBeInTheDocument();
    expect(screen.getByTestId('reply-interested')).toBeDisabled();
    expect(screen.getByTestId('reply-not_interested')).toBeDisabled();
    expect(screen.getByTestId('reply-interested')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText("You replied: I'm Interested")).toBeInTheDocument();
    const outgoing = screen.getAllByTestId('bubble-out');
    expect(outgoing.at(-1)).toHaveTextContent("I'm Interested");
  });

  it('unlocks buttons and offers retry when the tap fails', async () => {
    server.use(http.post(`${API}/api/v1/chat`, () => errorResponse(500, 'INTERNAL_ERROR')));
    const { user } = renderApp();
    await sendWhitening(user);
    await user.click(screen.getByTestId('reply-not_interested'));
    const notice = await screen.findByTestId('notice-button-failed');
    expect(screen.getByTestId('reply-not_interested')).toBeEnabled();
    server.resetHandlers();
    await user.click(within(notice).getByRole('button', { name: /retry/i }));
    expect(await screen.findByText(/won't send you more about this offer/)).toBeInTheDocument();
  });

  it('shows "answered elsewhere" when another tab already replied (FR-048)', async () => {
    server.use(
      http.post(`${API}/api/v1/chat`, () =>
        errorResponse(409, 'ALREADY_RESPONDED', [
          { field: 'selected_button_id', issue: 'not_interested' },
        ]),
      ),
    );
    const { user } = renderApp();
    await sendWhitening(user);
    await user.click(screen.getByTestId('reply-interested'));
    expect(await screen.findByText('Answered: Not Interested')).toBeInTheDocument();
    expect(screen.getByTestId('reply-not_interested')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.queryByTestId('notice-button-failed')).not.toBeInTheDocument();
  });

  it('shows a campaign error and loading retry', async () => {
    server.use(http.get(`${API}/api/v1/campaigns`, () => errorResponse(500, 'INTERNAL_ERROR')));
    const { user } = renderApp();
    const retry = await screen.findByRole('button', { name: 'Retry' });
    expect(screen.getByText("Couldn't load campaigns.")).toBeInTheDocument();
    server.resetHandlers();
    await user.click(retry);
    expect(await screen.findByTestId('trigger-free-dental-checkup-camp')).toBeInTheDocument();
  });

  it('reports a failed campaign send inline', async () => {
    server.use(
      http.post(`${API}/api/v1/campaigns/:id/send`, () => errorResponse(500, 'INTERNAL_ERROR')),
    );
    const { user } = renderApp();
    await user.click(await screen.findByTestId('trigger-free-dental-checkup-camp'));
    expect(
      await screen.findByText("Couldn't send the campaign. Please try again."),
    ).toBeInTheDocument();
  });

  it('sends the action with the server message id', async () => {
    let seen: ChatRequest | undefined;
    server.use(
      http.post(`${API}/api/v1/chat`, async ({ request }) => {
        seen = (await request.json()) as ChatRequest;
        return HttpResponse.json(chatReply(seen, 'ok'));
      }),
    );
    const { user } = renderApp();
    await sendWhitening(user);
    await user.click(screen.getByTestId('reply-interested'));
    await waitFor(() => expect(seen?.action?.campaign_id).toBe('teeth-whitening-festive-offer'));
    expect(seen?.action?.type).toBe('campaign_interested');
    expect(seen?.action?.message_id).toMatch(/^msg_test_/);
  });
});
