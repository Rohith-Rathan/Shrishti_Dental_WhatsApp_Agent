import { screen, waitFor, within } from '@testing-library/react';
import { delay, http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import type { ChatRequest } from '../../src/api/types';
import { API, chatReply, errorResponse } from '../msw/handlers';
import { server } from '../msw/server';
import { renderApp } from '../utils';

const list = () => screen.getByTestId('message-list');

describe('chat text flow (US1)', () => {
  it('shows the intro notice first, sends, shows typing, then the reply with read ticks', async () => {
    server.use(
      http.post(`${API}/api/v1/chat`, async ({ request }) => {
        const body = (await request.json()) as ChatRequest;
        await delay(80);
        return HttpResponse.json(chatReply(body, "We're open *Tuesday to Saturday*."));
      }),
    );
    const { user } = renderApp();
    const intro = screen.getByTestId('notice-intro');
    expect(intro).toHaveTextContent('automated assistant in a simulated WhatsApp demo');
    expect(intro).toHaveTextContent("don't share sensitive personal or medical details");

    await user.type(screen.getByLabelText('Type a message'), 'When are you open?{Enter}');
    expect(within(list()).getByText('When are you open?')).toBeInTheDocument();
    expect(await screen.findByTestId('typing-indicator')).toBeInTheDocument();
    expect(await within(list()).findByText('Tuesday to Saturday')).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByTestId('typing-indicator')).not.toBeInTheDocument());
    const outgoing = screen.getByTestId('bubble-out');
    expect(outgoing.querySelector('[data-status="read"]')).not.toBeNull();
    expect(within(outgoing).getByRole('img', { name: /Sent .* read/ })).toBeInTheDocument();
  });

  it('answers rapid messages in order (FR-046)', async () => {
    server.use(
      http.post(`${API}/api/v1/chat`, async ({ request }) => {
        const body = (await request.json()) as ChatRequest;
        await delay(body.message === 'first' ? 60 : 5);
        return HttpResponse.json(chatReply(body, `reply to ${body.message}`));
      }),
    );
    const { user } = renderApp();
    const input = screen.getByLabelText('Type a message');
    await user.type(input, 'first{Enter}');
    await user.type(input, 'second{Enter}');
    await user.type(input, 'third{Enter}');
    await within(list()).findByText('reply to third');
    const texts = [...list().querySelectorAll('[data-testid^="bubble-"]')].map((n) =>
      n.textContent?.replace(/\d{1,2}:\d{2}.*$/, '').trim(),
    );
    expect(texts).toEqual([
      'first',
      'reply to first',
      'second',
      'reply to second',
      'third',
      'reply to third',
    ]);
  });

  it('shows an inline error with retry, and retry succeeds', async () => {
    let calls = 0;
    server.use(
      http.post(`${API}/api/v1/chat`, async ({ request }) => {
        calls += 1;
        if (calls === 1) return errorResponse(500, 'INTERNAL_ERROR');
        return HttpResponse.json(chatReply((await request.json()) as ChatRequest, 'Back online.'));
      }),
    );
    const { user } = renderApp();
    await user.type(screen.getByLabelText('Type a message'), 'Hello{Enter}');
    const notice = await screen.findByTestId('notice-request-failed');
    expect(notice).toHaveTextContent("Couldn't reach the clinic assistant.");
    await user.click(within(notice).getByRole('button', { name: /retry/i }));
    expect(await within(list()).findByText('Back online.')).toBeInTheDocument();
    expect(screen.queryByTestId('notice-request-failed')).not.toBeInTheDocument();
  });

  it('pauses sending with a countdown when rate limited (FR-049)', async () => {
    server.use(
      http.post(`${API}/api/v1/chat`, () =>
        errorResponse(429, 'RATE_LIMITED', [{ field: 'retry_after_seconds', issue: '5' }], {
          'Retry-After': '5',
        }),
      ),
    );
    const { user } = renderApp();
    await user.type(screen.getByLabelText('Type a message'), 'spam{Enter}');
    const notice = await screen.findByTestId('notice-rate-limited');
    expect(notice).toHaveTextContent(/Please wait [45] seconds/);
    await user.type(screen.getByLabelText('Type a message'), 'again');
    expect(screen.getByTestId('send-button')).toBeDisabled();
    expect(screen.getByRole('status', { name: '' })).toHaveTextContent('Sending is paused');
  });

  it('shows "Connecting…" when the service is slow to wake (FR-051)', async () => {
    server.use(
      http.get(`${API}/api/v1/health`, async () => {
        await delay(3600);
        return HttpResponse.json({});
      }),
    );
    renderApp();
    expect(await screen.findByTestId('notice-connecting', {}, { timeout: 4000 })).toHaveTextContent(
      'Connecting to the clinic assistant…',
    );
    await waitFor(() => expect(screen.queryByTestId('notice-connecting')).not.toBeInTheDocument(), {
      timeout: 2000,
    });
  }, 10000);

  it('shows an unreachable notice with retry when health fails', async () => {
    server.use(http.get(`${API}/api/v1/health`, () => HttpResponse.error()));
    const { user } = renderApp();
    const notice = await screen.findByTestId('notice-unreachable');
    server.resetHandlers();
    await user.click(within(notice).getByRole('button', { name: /retry/i }));
    await waitFor(() => expect(screen.queryByTestId('notice-unreachable')).not.toBeInTheDocument());
  });
});
