import { request } from './client';

export function deleteSession(sessionId: string): Promise<void> {
  return request<void>(`/api/v1/sessions/${encodeURIComponent(sessionId)}`, { method: 'DELETE' });
}
