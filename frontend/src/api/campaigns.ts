import { request } from './client';
import type { CampaignListResponse, SendCampaignResponse } from './types';

export function listCampaigns(opts: { waking?: boolean } = {}): Promise<CampaignListResponse> {
  return request<CampaignListResponse>('/api/v1/campaigns', { waking: opts.waking });
}

export function sendCampaign(
  campaignId: string,
  sessionId: string,
  opts: { waking?: boolean } = {},
): Promise<SendCampaignResponse> {
  return request<SendCampaignResponse>(`/api/v1/campaigns/${encodeURIComponent(campaignId)}/send`, {
    method: 'POST',
    body: { session_id: sessionId },
    waking: opts.waking,
  });
}
