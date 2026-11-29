import { act, screen, waitFor, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import type { ChatRequest } from '../../src/api/types';
import { SESSION_KEY } from '../../src/lib/session';
import { saveTranscript, transcriptKey } from '../../src/state/persistence';
import type { UiMessage } from '../../src/state/types';
import { API, chatReply, errorResponse } from '../msw/handlers';
import { server } from '../msw/server';
import { renderApp } from '../utils';

const SID = '2b0c7f8e-4c1a-4d8e-9f0a-6a3b2c1d0e9f';

const storedCampaign: UiMessage = {
  id: 'msg_old_campaign',
  serverId: 'msg_old_campaign',
  role: 'clinic',
  kind: 'campaign',
  text: 'Old camp campaign text',
  createdAt: new Date().toISOString(),
  campaign: {
    id: 'free-dental-checkup-camp',
    title: 'Free Dental Check-up Camp',
    buttons: [
      { id: 'interested', label: "I'm Interested", action: 'campaign_interested' },
      { id: 'not_interested', label: 'Not Interested', action: 'campaign_not_interested' },
    ],
  },
};

function seed(messages: UiMessage[]) {
  localStorage.setItem(SESSION_KEY, SID);
  saveTranscript(SID, messages);
}

describe('session recovery (US4)', () => {
  it('restores the transcript after a refresh (FR-037)', async () => {
    seed([
      {
        id: 'p1',
        role: 'patient',
        kind: 'text',
        text: 'Earlier question',
        createdAt: new Date().toISOString(),
        status: 'read',
      },
    ]);
    renderApp();
    expect(screen.getByText('Earlier question')).toBeInTheDocument();
  });

  it('shows the context-reset notice and expires old buttons when the server lost the session (FR-047)', async () => {
    seed([storedCampaign]);
    server.use(
      http.post(`${API}/api/v1/chat`, async ({ request }) =>
        HttpResponse.json(
          chatReply((await request.json()) as ChatRequest, 'Hello again', {
            session_created: true,
          }),
        ),
      ),
    );
    const { user } = renderApp();
    await user.type(screen.getByLabelText('Type a message'), 'Hi{Enter}');
    expect(await screen.findByTestId('notice-context-reset')).toHaveTextContent(
      'Our assistant no longer has the earlier part of this chat.',
    );
    expect(screen.getByTestId('reply-interested')).toBeDisabled();
    expect(screen.getByText('Expired')).toBeInTheDocument();
    expect(screen.getByTestId('reply-interested')).toHaveAttribute('aria-describedby');
  });

  it('treats SESSION_EXPIRED on a button tap as a context reset, not an error', async () => {
    seed([storedCampaign]);
    server.use(http.post(`${API}/api/v1/chat`, () => errorResponse(409, 'SESSION_EXPIRED')));
    const { user } = renderApp();
    await user.click(screen.getByTestId('reply-interested'));
    expect(await screen.findByTestId('notice-context-reset')).toBeInTheDocument();
    expect(screen.queryByTestId('notice-button-failed')).not.toBeInTheDocument();
    expect(screen.getByText('Expired')).toBeInTheDocument();
  });

  it('starts a new chat: new session id, cleared storage and server DELETE (FR-010)', async () => {
    seed([
      {
        id: 'p1',
        role: 'patient',
        kind: 'text',
        text: 'Old message',
        createdAt: new Date().toISOString(),
        status: 'read',
      },
    ]);
    let deleted = '';
    server.use(
      http.delete(`${API}/api/v1/sessions/:id`, ({ params }) => {
        deleted = String(params.id);
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { user } = renderApp();
    await user.click(await screen.findByRole('button', { name: /new chat/i }));
    await user.click(screen.getByRole('button', { name: 'Start new chat' }));
    expect(screen.queryByText('Old message')).not.toBeInTheDocument();
    expect(localStorage.getItem(SESSION_KEY)).not.toBe(SID);
    expect(localStorage.getItem(transcriptKey(SID))).toBeNull();
    await waitFor(() => expect(deleted).toBe(SID));
  });

  it('re-hydrates when another tab writes the transcript (FR-048)', async () => {
    seed([]);
    renderApp();
    const otherTab: UiMessage[] = [
      {
        id: 'x1',
        role: 'patient',
        kind: 'text',
        text: 'Sent from another tab',
        createdAt: new Date().toISOString(),
        status: 'read',
      },
    ];
    act(() => {
      saveTranscript(SID, otherTab);
      window.dispatchEvent(new StorageEvent('storage', { key: transcriptKey(SID) }));
    });
    expect(
      await within(screen.getByTestId('message-list')).findByText('Sent from another tab'),
    ).toBeInTheDocument();
  });

  it('follows a session switch made in another tab', async () => {
    seed([]);
    renderApp();
    const other = '3c1d8f9e-5d2b-4e9f-8a1b-7b4c3d2e1f0a';
    act(() => {
      saveTranscript(other, [
        {
          id: 'y1',
          role: 'patient',
          kind: 'text',
          text: 'Other session',
          createdAt: new Date().toISOString(),
          status: 'read',
        },
      ]);
      localStorage.setItem(SESSION_KEY, other);
      window.dispatchEvent(new StorageEvent('storage', { key: SESSION_KEY, newValue: other }));
    });
    expect(await screen.findByText('Other session')).toBeInTheDocument();
  });
});
