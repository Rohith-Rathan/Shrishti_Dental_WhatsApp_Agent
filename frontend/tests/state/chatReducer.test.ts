import { describe, expect, it } from 'vitest';
import {
  chatReducer,
  hasConversation,
  initialState,
  pendingCount,
} from '../../src/state/chatReducer';
import type { ChatState, UiMessage } from '../../src/state/types';

const campaignMessage: UiMessage = {
  id: 'c1',
  serverId: 'c1',
  role: 'clinic',
  kind: 'campaign',
  text: 'Offer',
  createdAt: '2026-11-29T10:00:00Z',
  campaign: {
    id: 'camp',
    title: 'Camp',
    buttons: [
      { id: 'interested', label: "I'm Interested", action: 'campaign_interested' },
      { id: 'not_interested', label: 'Not Interested', action: 'campaign_not_interested' },
    ],
  },
};

const reply: UiMessage = {
  id: 'r1',
  role: 'clinic',
  kind: 'text',
  text: 'ok',
  createdAt: '2026-11-29T10:00:01Z',
};

function withText(): ChatState {
  return chatReducer(initialState('s'), {
    type: 'SEND_QUEUED',
    message: {
      id: 'l1',
      role: 'patient',
      kind: 'text',
      text: 'hi',
      createdAt: '2026-11-29T10:00:00Z',
      status: 'pending',
    },
  });
}

describe('chatReducer tick transitions (DM §4)', () => {
  it('moves pending -> sent -> delivered -> read', () => {
    let state = withText();
    state = chatReducer(state, { type: 'SEND_ACCEPTED', clientId: 'l1' });
    expect(state.messages[0]!.status).toBe('sent');
    state = chatReducer(state, { type: 'SEND_DELIVERED', clientId: 'l1' });
    expect(state.messages[0]!.status).toBe('delivered');
    state = chatReducer(state, { type: 'SEND_SUCCESS', clientId: 'l1', serverId: 'srv', reply });
    expect(state.messages[0]!.status).toBe('read');
    expect(state.messages[1]).toEqual(reply);
    expect(pendingCount(state.messages)).toBe(0);
  });

  it('failure adds an error notice that retry removes', () => {
    let state = chatReducer(withText(), { type: 'SEND_FAILURE', clientId: 'l1' });
    expect(state.messages[0]!.status).toBe('failed');
    expect(state.messages[1]!.notice).toMatchObject({
      code: 'request_failed',
      retryClientId: 'l1',
    });
    state = chatReducer(state, { type: 'RETRY', clientId: 'l1' });
    expect(state.messages).toHaveLength(1);
    expect(state.messages[0]!.status).toBe('pending');
  });
});

describe('chatReducer reply buttons (FR-008, FR-047, FR-048)', () => {
  const base = chatReducer(initialState('s'), { type: 'CAMPAIGN_SENT', message: campaignMessage });

  it('locks on tap and records the selection on success', () => {
    let state = chatReducer(base, {
      type: 'BUTTON_TAPPED',
      messageId: 'c1',
      buttonId: 'interested',
      clientId: 'l2',
      label: "I'm Interested",
    });
    expect(state.messages[0]!.campaign!.pendingButtonId).toBe('interested');
    expect(state.messages[1]).toMatchObject({ kind: 'campaign_reply', text: "I'm Interested" });
    state = chatReducer(state, {
      type: 'BUTTON_SUCCESS',
      messageId: 'c1',
      buttonId: 'interested',
      clientId: 'l2',
      serverId: 'srv',
      reply,
    });
    expect(state.messages[0]!.campaign).toMatchObject({
      selectedButtonId: 'interested',
      pendingButtonId: undefined,
    });
  });

  it('unlocks and shows a retry notice on failure', () => {
    let state = chatReducer(base, {
      type: 'BUTTON_TAPPED',
      messageId: 'c1',
      buttonId: 'not_interested',
      clientId: 'l2',
      label: 'Not Interested',
    });
    state = chatReducer(state, {
      type: 'BUTTON_FAILURE',
      messageId: 'c1',
      buttonId: 'not_interested',
      clientId: 'l2',
    });
    expect(state.messages[0]!.campaign!.pendingButtonId).toBeUndefined();
    expect(state.messages.find((m) => m.id === 'l2')).toBeUndefined();
    expect(state.messages.at(-1)!.notice).toMatchObject({ code: 'button_failed' });
  });

  it('marks answered elsewhere', () => {
    let state = chatReducer(base, {
      type: 'BUTTON_TAPPED',
      messageId: 'c1',
      buttonId: 'interested',
      clientId: 'l2',
      label: "I'm Interested",
    });
    state = chatReducer(state, {
      type: 'BUTTON_ALREADY',
      messageId: 'c1',
      clientId: 'l2',
      selected: 'not_interested',
    });
    expect(state.messages[0]!.campaign).toMatchObject({
      selectedButtonId: 'not_interested',
      answeredElsewhere: true,
    });
  });

  it('context reset expires unanswered campaigns and inserts a notice', () => {
    const state = chatReducer(base, { type: 'CONTEXT_RESET' });
    expect(state.messages[0]!.campaign!.expired).toBe(true);
    expect(state.messages.at(-1)!.notice!.code).toBe('context_reset');
    expect(hasConversation(state.messages)).toBe(true);
    expect(hasConversation([state.messages.at(-1)!])).toBe(false);
  });
});

describe('chatReducer misc', () => {
  it('handles rate limits, campaigns and reset', () => {
    let state = chatReducer(withText(), { type: 'RATE_LIMITED', until: 123, clientId: 'l1' });
    expect(state.rateLimitedUntil).toBe(123);
    expect(state.messages[0]!.status).toBe('failed');
    state = chatReducer(state, { type: 'RATE_LIMIT_CLEARED' });
    expect(state.rateLimitedUntil).toBeNull();
    state = chatReducer(state, { type: 'CAMPAIGN_SENDING', campaignId: 'x' });
    expect(state.sendingCampaignId).toBe('x');
    state = chatReducer(state, { type: 'CAMPAIGN_SEND_FAILED', error: 'nope' });
    expect(state).toMatchObject({ sendingCampaignId: null, campaignError: 'nope' });
    state = chatReducer(state, { type: 'PANEL', open: true });
    state = chatReducer(state, { type: 'RESET', sessionId: 'new' });
    expect(state).toMatchObject({ sessionId: 'new', messages: [], panelOpen: true });
  });
});
