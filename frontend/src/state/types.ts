import type { ButtonId, CampaignSummary, ReplyButton } from '../api/types';

/** data-model.md UiMessage.status — drives the simulated tick icons (DM §4 tick table). */
export type MessageStatus = 'pending' | 'sent' | 'delivered' | 'read' | 'failed';

/** data-model.md UiMessage.kind */
export type MessageKind = 'text' | 'campaign' | 'campaign_reply' | 'system_notice';

export type NoticeCode = 'context_reset' | 'rate_limited' | 'request_failed' | 'button_failed';

export interface UiNotice {
  code: NoticeCode;
  variant: 'info' | 'warning' | 'error';
  retryClientId?: string;
  retryButton?: { messageId: string; buttonId: ButtonId };
  until?: number;
}

/** data-model.md UiMessage.campaign (with the `expired` flag from FR-047). */
export interface UiCampaign {
  id: string;
  title: string;
  buttons: ReplyButton[];
  selectedButtonId?: ButtonId;
  pendingButtonId?: ButtonId;
  answeredElsewhere?: boolean;
  expired?: boolean;
}

/** data-model.md UiMessage.id / role / kind / text / createdAt / status / campaign */
export interface UiMessage {
  id: string;
  role: 'patient' | 'clinic' | 'system';
  kind: MessageKind;
  text: string;
  createdAt: string;
  status?: MessageStatus;
  serverId?: string;
  campaign?: UiCampaign;
  notice?: UiNotice;
}

export type ServiceStatus = 'checking' | 'ready' | 'waking' | 'unreachable';
export type LoadStatus = 'idle' | 'loading' | 'ready' | 'error';

export interface ChatState {
  sessionId: string;
  messages: UiMessage[];
  isTyping: boolean;
  campaigns: CampaignSummary[];
  campaignsStatus: LoadStatus;
  sendingCampaignId: string | null;
  sentCampaignId: string | null;
  campaignError: string | null;
  serviceStatus: ServiceStatus;
  rateLimitedUntil: number | null;
  panelOpen: boolean;
}

export const MAX_PENDING = 5; // FR-046
export const MAX_STORED_MESSAGES = 100; // FR-037
