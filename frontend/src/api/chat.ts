import { request } from './client';
import type { ChatRequest, ChatResponse } from './types';

export function sendChat(
  body: ChatRequest,
  opts: { waking?: boolean } = {},
): Promise<ChatResponse> {
  return request<ChatResponse>('/api/v1/chat', { method: 'POST', body, waking: opts.waking });
}
