import {
  useCallback,
  useLayoutEffect,
  useEffect,
  useMemo,
  useReducer,
  useRef,
  type ReactNode,
} from 'react';
import { listCampaigns, sendCampaign as apiSendCampaign } from '../api/campaigns';
import { sendChat } from '../api/chat';
import { ApiError } from '../api/client';
import { resetWarmup, warmUpService } from '../api/health';
import { deleteSession } from '../api/sessions';
import type { ButtonId } from '../api/types';
import {
  getOrCreateSessionId,
  isValidSessionId,
  newClientId,
  rotateSession,
  SESSION_KEY,
} from '../lib/session';
import {
  chatReducer,
  fromReply,
  fromServerMessage,
  hasConversation,
  initialState,
  pendingCount,
  type ChatAction,
} from './chatReducer';
import {
  clearTranscript,
  loadTranscript,
  purgeStaleTranscripts,
  saveTranscript,
  transcriptKey,
} from './persistence';
import { ChatContext, type ChatApi } from './chatContext';
import { MAX_PENDING, type ChatState } from './types';

export const WAKING_NOTICE_DELAY_MS = 3000; // FR-051
export const DELIVERED_DELAY_MS = 350;

type Job =
  | { kind: 'text'; clientId: string; text: string }
  | { kind: 'button'; clientId: string; messageId: string; buttonId: ButtonId };

function init(): ChatState {
  purgeStaleTranscripts();
  const sessionId = getOrCreateSessionId();
  return initialState(sessionId, loadTranscript(sessionId));
}

export function ChatProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(chatReducer, undefined, init);
  const stateRef = useRef(state);
  useLayoutEffect(() => {
    stateRef.current = state;
  });
  const queue = useRef<Job[]>([]);
  const running = useRef(false);
  const generation = useRef(0); // bumps on New chat so stale responses are ignored

  const act = useCallback((action: ChatAction) => dispatch(action), []);

  // Persist the transcript after every change (FR-037).
  useEffect(() => {
    saveTranscript(state.sessionId, state.messages);
  }, [state.sessionId, state.messages]);

  // Multi-tab consistency (FR-048).
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      const current = stateRef.current;
      if (
        event.key === SESSION_KEY &&
        isValidSessionId(event.newValue) &&
        event.newValue !== current.sessionId
      ) {
        generation.current += 1;
        queue.current = [];
        act({ type: 'RESET', sessionId: event.newValue, messages: loadTranscript(event.newValue) });
        return;
      }
      if (event.key === transcriptKey(current.sessionId) && !running.current) {
        act({ type: 'HYDRATE', messages: loadTranscript(current.sessionId) });
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, [act]);

  const waking = () => stateRef.current.serviceStatus !== 'ready';

  const handleRateLimit = (error: ApiError, clientId?: string) => {
    const seconds = error.retryAfterSeconds ?? 10;
    act({ type: 'RATE_LIMITED', until: Date.now() + seconds * 1000, clientId });
  };

  const runText = async (job: Extract<Job, { kind: 'text' }>, gen: number) => {
    act({ type: 'SEND_ACCEPTED', clientId: job.clientId });
    const deliveredTimer = setTimeout(
      () => act({ type: 'SEND_DELIVERED', clientId: job.clientId }),
      DELIVERED_DELAY_MS,
    );
    try {
      const response = await sendChat(
        {
          session_id: stateRef.current.sessionId,
          message: job.text,
          client_message_id: job.clientId,
        },
        { waking: waking() },
      );
      if (gen !== generation.current) return;
      if (stateRef.current.serviceStatus !== 'ready')
        act({ type: 'SERVICE_STATUS', status: 'ready' });
      if (response.session_created && hasConversation(stateRef.current.messages, job.clientId)) {
        act({ type: 'CONTEXT_RESET', beforeId: job.clientId });
      }
      act({
        type: 'SEND_SUCCESS',
        clientId: job.clientId,
        serverId: response.user_message.id,
        reply: fromReply(response.reply),
      });
    } catch (error) {
      if (gen !== generation.current) return;
      if (error instanceof ApiError && error.code === 'RATE_LIMITED')
        handleRateLimit(error, job.clientId);
      else act({ type: 'SEND_FAILURE', clientId: job.clientId });
    } finally {
      clearTimeout(deliveredTimer);
    }
  };

  const runButton = async (job: Extract<Job, { kind: 'button' }>, gen: number) => {
    const message = stateRef.current.messages.find((m) => m.id === job.messageId);
    const button = message?.campaign?.buttons.find((b) => b.id === job.buttonId);
    if (!message?.campaign || !button) return;
    try {
      const response = await sendChat(
        {
          session_id: stateRef.current.sessionId,
          action: {
            type: button.action,
            campaign_id: message.campaign.id,
            message_id: message.serverId ?? message.id,
          },
        },
        { waking: waking() },
      );
      if (gen !== generation.current) return;
      act({
        type: 'BUTTON_SUCCESS',
        messageId: job.messageId,
        buttonId: job.buttonId,
        clientId: job.clientId,
        serverId: response.user_message.id,
        reply: fromReply(response.reply),
      });
    } catch (error) {
      if (gen !== generation.current) return;
      if (error instanceof ApiError && error.code === 'ALREADY_RESPONDED') {
        act({
          type: 'BUTTON_ALREADY',
          messageId: job.messageId,
          clientId: job.clientId,
          selected: error.detail('selected_button_id') as ButtonId | undefined,
        });
      } else if (
        error instanceof ApiError &&
        (error.code === 'SESSION_EXPIRED' || error.code === 'CAMPAIGN_NOT_SENT')
      ) {
        act({ type: 'BUTTON_EXPIRED', clientId: job.clientId });
      } else {
        act({
          type: 'BUTTON_FAILURE',
          messageId: job.messageId,
          buttonId: job.buttonId,
          clientId: job.clientId,
        });
        if (error instanceof ApiError && error.code === 'RATE_LIMITED') handleRateLimit(error);
      }
    }
  };

  const pump = async () => {
    if (running.current) return;
    running.current = true;
    act({ type: 'TYPING', on: true });
    try {
      while (queue.current.length > 0) {
        const job = queue.current.shift()!;
        const gen = generation.current;
        if (job.kind === 'text') await runText(job, gen);
        else await runButton(job, gen);
      }
    } finally {
      running.current = false;
      act({ type: 'TYPING', on: false });
    }
  };

  const enqueue = (job: Job) => {
    queue.current.push(job);
    void pump();
  };

  // Clear the rate limit at its deadline even if its notice is no longer on screen.
  useEffect(() => {
    if (state.rateLimitedUntil === null) return;
    const timer = setTimeout(
      () => act({ type: 'RATE_LIMIT_CLEARED' }),
      Math.max(0, state.rateLimitedUntil - Date.now()),
    );
    return () => clearTimeout(timer);
  }, [state.rateLimitedUntil, act]);

  const canSend = state.rateLimitedUntil === null && pendingCount(state.messages) < MAX_PENDING;

  const sendText = (raw: string): boolean => {
    const text = raw.trim();
    const current = stateRef.current;
    if (!text || text.length > 2000) return false;
    if (current.rateLimitedUntil !== null && current.rateLimitedUntil > Date.now()) return false;
    if (pendingCount(current.messages) >= MAX_PENDING) return false;
    const clientId = newClientId();
    act({
      type: 'SEND_QUEUED',
      message: {
        id: clientId,
        role: 'patient',
        kind: 'text',
        text,
        createdAt: new Date().toISOString(),
        status: 'pending',
      },
    });
    enqueue({ kind: 'text', clientId, text });
    return true;
  };

  const retry = (clientId: string) => {
    const message = stateRef.current.messages.find((m) => m.id === clientId);
    if (!message || message.status !== 'failed') return;
    act({ type: 'RETRY', clientId });
    enqueue({ kind: 'text', clientId, text: message.text });
  };

  const tapReplyButton = (messageId: string, buttonId: ButtonId) => {
    const message = stateRef.current.messages.find((m) => m.id === messageId);
    const campaign = message?.campaign;
    const button = campaign?.buttons.find((b) => b.id === buttonId);
    if (
      !campaign ||
      !button ||
      campaign.selectedButtonId ||
      campaign.pendingButtonId ||
      campaign.expired
    )
      return;
    const clientId = newClientId();
    act({ type: 'BUTTON_TAPPED', messageId, buttonId, clientId, label: button.label });
    enqueue({ kind: 'button', clientId, messageId, buttonId });
  };

  const loadCampaigns = useCallback(() => {
    if (stateRef.current.campaignsStatus === 'loading') return;
    act({ type: 'CAMPAIGNS_STATUS', status: 'loading' });
    listCampaigns({ waking: stateRef.current.serviceStatus !== 'ready' })
      .then((res) => act({ type: 'CAMPAIGNS_STATUS', status: 'ready', campaigns: res.campaigns }))
      .catch(() => act({ type: 'CAMPAIGNS_STATUS', status: 'error' }));
  }, [act]);

  const triggerCampaign = async (campaignId: string): Promise<boolean> => {
    if (stateRef.current.sendingCampaignId) return false;
    const gen = generation.current;
    act({ type: 'CAMPAIGN_SENDING', campaignId });
    try {
      const response = await apiSendCampaign(campaignId, stateRef.current.sessionId, {
        waking: waking(),
      });
      if (gen !== generation.current) return false;
      if (response.session_created && hasConversation(stateRef.current.messages)) {
        act({ type: 'CONTEXT_RESET' });
      }
      act({ type: 'CAMPAIGN_SENT', message: fromServerMessage(response.message) });
      setTimeout(() => act({ type: 'CAMPAIGN_SENT_CLEAR' }), 1200);
      return true;
    } catch (error) {
      if (error instanceof ApiError && error.code === 'RATE_LIMITED') handleRateLimit(error);
      act({
        type: 'CAMPAIGN_SEND_FAILED',
        error:
          error instanceof ApiError && error.code === 'RATE_LIMITED'
            ? 'Too many requests. Please wait a few seconds.'
            : "Couldn't send the campaign. Please try again.",
      });
      return false;
    }
  };

  const checkService = useCallback(() => {
    act({ type: 'SERVICE_STATUS', status: 'checking' });
    let settled = false;
    const timer = setTimeout(() => {
      if (!settled) act({ type: 'SERVICE_STATUS', status: 'waking' });
    }, WAKING_NOTICE_DELAY_MS);
    warmUpService()
      .then(() => act({ type: 'SERVICE_STATUS', status: 'ready' }))
      .catch(() => {
        resetWarmup();
        act({ type: 'SERVICE_STATUS', status: 'unreachable' });
      })
      .finally(() => {
        settled = true;
        clearTimeout(timer);
      });
  }, [act]);

  const newChat = () => {
    const old = stateRef.current.sessionId;
    generation.current += 1;
    queue.current = [];
    deleteSession(old).catch(() => undefined);
    clearTranscript(old);
    act({ type: 'RESET', sessionId: rotateSession() });
  };

  const value: ChatApi = {
    state,
    canSend,
    sendText,
    retry,
    tapReplyButton,
    loadCampaigns,
    triggerCampaign,
    checkService,
    newChat,
    clearRateLimit: () => act({ type: 'RATE_LIMIT_CLEARED' }),
    setPanelOpen: (open: boolean) => act({ type: 'PANEL', open }),
    dismiss: (id: string) => act({ type: 'REMOVE_MESSAGE', id }),
  };
  // Functions above close over refs only, so a per-render object is fine; memo on state.
  const memo = useMemo(() => value, [state, canSend]); // eslint-disable-line react-hooks/exhaustive-deps
  return <ChatContext.Provider value={memo}>{children}</ChatContext.Provider>;
}
