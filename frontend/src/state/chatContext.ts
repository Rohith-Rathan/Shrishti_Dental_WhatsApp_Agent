import { createContext } from 'react';
import type { ButtonId } from '../api/types';
import type { ChatState } from './types';

export interface ChatApi {
  state: ChatState;
  canSend: boolean;
  sendText: (text: string) => boolean;
  retry: (clientId: string) => void;
  tapReplyButton: (messageId: string, buttonId: ButtonId) => void;
  loadCampaigns: () => void;
  triggerCampaign: (campaignId: string) => Promise<boolean>;
  checkService: () => void;
  newChat: () => void;
  clearRateLimit: () => void;
  setPanelOpen: (open: boolean) => void;
  dismiss: (id: string) => void;
}

export const ChatContext = createContext<ChatApi | null>(null);
