import { request } from './client';
import type { HealthResponse } from './types';

/** Connection / wake-up check (FR-051). Allows up to 60 s while a sleeping host starts. */
export function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return request<HealthResponse>('/api/v1/health', { waking: true, signal });
}

let warmup: Promise<HealthResponse> | null = null;

/** Fire-and-forget wake-up started by the landing page; shared with the chat page. */
export function warmUpService(): Promise<HealthResponse> {
  if (!warmup) {
    warmup = getHealth().catch((err: unknown) => {
      warmup = null;
      throw err;
    });
  }
  return warmup;
}

export function resetWarmup(): void {
  warmup = null;
}
