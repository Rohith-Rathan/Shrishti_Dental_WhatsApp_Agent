import type { ButtonId, CampaignSummary, Message, Reply } from '../api/types';
import type { ChatState, LoadStatus, ServiceStatus, UiMessage, UiNotice } from './types';

export type ChatAction =
  | { type: 'HYDRATE'; messages: UiMessage[] }
  | { type: 'RESET'; sessionId: string; messages?: UiMessage[] }
  | { type: 'SEND_QUEUED'; message: UiMessage }
  | { type: 'SEND_ACCEPTED'; clientId: string }
  | { type: 'SEND_DELIVERED'; clientId: string }
  | { type: 'SEND_SUCCESS'; clientId: string; serverId: string; reply: UiMessage }
  | { type: 'SEND_FAILURE'; clientId: string }
  | { type: 'RETRY'; clientId: string }
  | { type: 'TYPING'; on: boolean }
  | {
      type: 'BUTTON_TAPPED';
      messageId: string;
      buttonId: ButtonId;
      clientId: string;
      label: string;
    }
  | {
      type: 'BUTTON_SUCCESS';
      messageId: string;
      buttonId: ButtonId;
      clientId: string;
      serverId: string;
      reply: UiMessage;
    }
  | { type: 'BUTTON_FAILURE'; messageId: string; buttonId: ButtonId; clientId: string }
  | { type: 'BUTTON_ALREADY'; messageId: string; clientId: string; selected: ButtonId | undefined }
  | { type: 'BUTTON_EXPIRED'; clientId: string }
  | { type: 'CONTEXT_RESET'; beforeId?: string }
  | { type: 'CAMPAIGNS_STATUS'; status: LoadStatus; campaigns?: CampaignSummary[] }
  | { type: 'CAMPAIGN_SENDING'; campaignId: string }
  | { type: 'CAMPAIGN_SENT'; message: UiMessage }
  | { type: 'CAMPAIGN_SENT_CLEAR' }
  | { type: 'CAMPAIGN_SEND_FAILED'; error: string }
  | { type: 'SERVICE_STATUS'; status: ServiceStatus }
  | { type: 'RATE_LIMITED'; until: number; clientId?: string }
  | { type: 'RATE_LIMIT_CLEARED' }
  | { type: 'REMOVE_MESSAGE'; id: string }
  | { type: 'PANEL'; open: boolean };

export function initialState(sessionId: string, messages: UiMessage[] = []): ChatState {
  return {
    sessionId,
    messages,
    isTyping: false,
    campaigns: [],
    campaignsStatus: 'idle',
    sendingCampaignId: null,
    sentCampaignId: null,
    campaignError: null,
    serviceStatus: 'checking',
    rateLimitedUntil: null,
    panelOpen: false,
  };
}

let noticeSeq = 0;
export function noticeMessage(text: string, notice: UiNotice): UiMessage {
  noticeSeq += 1;
  return {
    id: `notice_${Date.now()}_${noticeSeq}`,
    role: 'system',
    kind: 'system_notice',
    text,
    createdAt: new Date().toISOString(),
    notice,
  };
}

export function fromServerMessage(message: Message): UiMessage {
  return {
    id: message.id,
    serverId: message.id,
    role: message.role,
    kind: message.kind,
    text: message.text,
    createdAt: message.created_at,
    campaign: message.campaign
      ? {
          id: message.campaign.id,
          title: message.campaign.title,
          buttons: message.campaign.buttons,
        }
      : undefined,
  };
}

export function fromReply(reply: Reply): UiMessage {
  return {
    id: reply.id,
    serverId: reply.id,
    role: 'clinic',
    kind: 'text',
    text: reply.text,
    createdAt: reply.created_at,
  };
}

const mapMessage = (
  messages: UiMessage[],
  id: string,
  fn: (m: UiMessage) => UiMessage,
): UiMessage[] => messages.map((m) => (m.id === id ? fn(m) : m));

const dropNotices = (messages: UiMessage[], predicate: (n: UiNotice) => boolean): UiMessage[] =>
  messages.filter((m) => !(m.kind === 'system_notice' && m.notice && predicate(m.notice)));

function insertBefore(
  messages: UiMessage[],
  beforeId: string | undefined,
  item: UiMessage,
): UiMessage[] {
  const index = beforeId ? messages.findIndex((m) => m.id === beforeId) : -1;
  if (index < 0) return [...messages, item];
  return [...messages.slice(0, index), item, ...messages.slice(index)];
}

function expireCampaigns(messages: UiMessage[]): UiMessage[] {
  return messages.map((m) =>
    m.kind === 'campaign' && m.campaign && !m.campaign.selectedButtonId
      ? { ...m, campaign: { ...m.campaign, expired: true, pendingButtonId: undefined } }
      : m,
  );
}

export function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case 'HYDRATE':
      return { ...state, messages: action.messages };
    case 'RESET':
      return {
        ...initialState(action.sessionId, action.messages ?? []),
        campaigns: state.campaigns,
        campaignsStatus: state.campaignsStatus,
        serviceStatus: state.serviceStatus,
        panelOpen: state.panelOpen,
      };
    case 'SEND_QUEUED':
      return { ...state, messages: [...state.messages, action.message] };
    case 'SEND_ACCEPTED':
      return {
        ...state,
        messages: mapMessage(state.messages, action.clientId, (m) =>
          m.status === 'pending' ? { ...m, status: 'sent' } : m,
        ),
      };
    case 'SEND_DELIVERED':
      return {
        ...state,
        messages: mapMessage(state.messages, action.clientId, (m) =>
          m.status === 'sent' ? { ...m, status: 'delivered' } : m,
        ),
      };
    case 'SEND_SUCCESS':
      return {
        ...state,
        messages: [
          ...mapMessage(state.messages, action.clientId, (m) => ({
            ...m,
            status: 'read',
            serverId: action.serverId,
          })),
          action.reply,
        ],
      };
    case 'SEND_FAILURE':
      return {
        ...state,
        messages: insertAfter(
          mapMessage(state.messages, action.clientId, (m) => ({ ...m, status: 'failed' })),
          action.clientId,
          noticeMessage('', {
            code: 'request_failed',
            variant: 'error',
            retryClientId: action.clientId,
          }),
        ),
      };
    case 'RETRY':
      return {
        ...state,
        messages: dropNotices(
          mapMessage(state.messages, action.clientId, (m) => ({ ...m, status: 'pending' })),
          (n) => n.retryClientId === action.clientId,
        ),
      };
    case 'TYPING':
      return { ...state, isTyping: action.on };
    case 'BUTTON_TAPPED': {
      const reply: UiMessage = {
        id: action.clientId,
        role: 'patient',
        kind: 'campaign_reply',
        text: action.label,
        createdAt: new Date().toISOString(),
        status: 'sent',
      };
      const messages = dropNotices(
        mapMessage(state.messages, action.messageId, (m) =>
          m.campaign ? { ...m, campaign: { ...m.campaign, pendingButtonId: action.buttonId } } : m,
        ),
        (n) => n.retryButton?.messageId === action.messageId,
      );
      return { ...state, messages: [...messages, reply] };
    }
    case 'BUTTON_SUCCESS':
      return {
        ...state,
        messages: [
          ...mapMessage(
            mapMessage(state.messages, action.messageId, (m) =>
              m.campaign
                ? {
                    ...m,
                    campaign: {
                      ...m.campaign,
                      pendingButtonId: undefined,
                      selectedButtonId: action.buttonId,
                    },
                  }
                : m,
            ),
            action.clientId,
            (m) => ({ ...m, status: 'read', serverId: action.serverId }),
          ),
          action.reply,
        ],
      };
    case 'BUTTON_FAILURE':
      return {
        ...state,
        messages: [
          ...mapMessage(state.messages, action.messageId, (m) =>
            m.campaign ? { ...m, campaign: { ...m.campaign, pendingButtonId: undefined } } : m,
          ).filter((m) => m.id !== action.clientId),
          noticeMessage('', {
            code: 'button_failed',
            variant: 'error',
            retryButton: { messageId: action.messageId, buttonId: action.buttonId },
          }),
        ],
      };
    case 'BUTTON_ALREADY':
      return {
        ...state,
        messages: mapMessage(state.messages, action.messageId, (m) =>
          m.campaign
            ? {
                ...m,
                campaign: {
                  ...m.campaign,
                  pendingButtonId: undefined,
                  selectedButtonId: action.selected ?? m.campaign.pendingButtonId,
                  answeredElsewhere: true,
                },
              }
            : m,
        ).filter((m) => m.id !== action.clientId),
      };
    case 'BUTTON_EXPIRED':
      return chatReducer(
        { ...state, messages: state.messages.filter((m) => m.id !== action.clientId) },
        { type: 'CONTEXT_RESET' },
      );
    case 'CONTEXT_RESET': {
      const already = state.messages.some(
        (m, i) => m.notice?.code === 'context_reset' && i === state.messages.length - 1,
      );
      const expired = expireCampaigns(state.messages);
      if (already) return { ...state, messages: expired };
      return {
        ...state,
        messages: insertBefore(
          expired,
          action.beforeId,
          noticeMessage('', { code: 'context_reset', variant: 'warning' }),
        ),
      };
    }
    case 'CAMPAIGNS_STATUS':
      return {
        ...state,
        campaignsStatus: action.status,
        campaigns: action.campaigns ?? state.campaigns,
      };
    case 'CAMPAIGN_SENDING':
      return { ...state, sendingCampaignId: action.campaignId, campaignError: null };
    case 'CAMPAIGN_SENT':
      return {
        ...state,
        messages: [...state.messages, action.message],
        sentCampaignId: action.message.campaign?.id ?? null,
        sendingCampaignId: null,
      };
    case 'CAMPAIGN_SENT_CLEAR':
      return { ...state, sentCampaignId: null };
    case 'CAMPAIGN_SEND_FAILED':
      return { ...state, sendingCampaignId: null, campaignError: action.error };
    case 'SERVICE_STATUS':
      return { ...state, serviceStatus: action.status };
    case 'RATE_LIMITED': {
      let messages = dropNotices(state.messages, (n) => n.code === 'rate_limited');
      if (action.clientId) {
        messages = mapMessage(messages, action.clientId, (m) =>
          m.kind === 'text' ? { ...m, status: 'failed' } : m,
        );
      }
      messages = [
        ...messages,
        noticeMessage('', {
          code: 'rate_limited',
          variant: 'warning',
          until: action.until,
          retryClientId: action.clientId,
        }),
      ];
      return { ...state, rateLimitedUntil: action.until, messages };
    }
    case 'RATE_LIMIT_CLEARED':
      return { ...state, rateLimitedUntil: null };
    case 'REMOVE_MESSAGE':
      return { ...state, messages: state.messages.filter((m) => m.id !== action.id) };
    case 'PANEL':
      return { ...state, panelOpen: action.open };
    default:
      return state;
  }
}

function insertAfter(messages: UiMessage[], afterId: string, item: UiMessage): UiMessage[] {
  const index = messages.findIndex((m) => m.id === afterId);
  if (index < 0) return [...messages, item];
  return [...messages.slice(0, index + 1), item, ...messages.slice(index + 1)];
}

/** Text messages still waiting for a reply (FR-046 limit). */
export function pendingCount(messages: UiMessage[]): number {
  return messages.filter(
    (m) =>
      m.role === 'patient' &&
      (m.status === 'pending' || m.status === 'sent' || m.status === 'delivered'),
  ).length;
}

export function hasConversation(messages: UiMessage[], excludeId?: string): boolean {
  return messages.some((m) => m.kind !== 'system_notice' && m.id !== excludeId);
}
