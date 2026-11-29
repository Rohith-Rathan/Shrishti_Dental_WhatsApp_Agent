import { delay, http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { listCampaigns } from '../../src/api/campaigns';
import { sendChat } from '../../src/api/chat';
import { ApiError, apiBaseUrl, request } from '../../src/api/client';
import { getClinic } from '../../src/api/clinic';
import { deleteSession } from '../../src/api/sessions';
import { API, errorResponse } from '../msw/handlers';
import { server } from '../msw/server';

describe('api client', () => {
  it('uses the configured base URL without a trailing slash', () => {
    expect(apiBaseUrl()).toBe('http://localhost:8000');
  });

  it('returns parsed JSON for wrappers', async () => {
    const campaigns = await listCampaigns();
    expect(campaigns.campaigns).toHaveLength(3);
    const clinic = await getClinic();
    expect(clinic.name).toBe('Srishti Dental Clinic');
    await expect(deleteSession('2b0c7f8e-4c1a-4d8e-9f0a-6a3b2c1d0e9f')).resolves.toBeUndefined();
  });

  it('parses the error envelope including retry-after', async () => {
    server.use(
      http.post(`${API}/api/v1/chat`, () =>
        errorResponse(429, 'RATE_LIMITED', [{ field: 'retry_after_seconds', issue: '7' }], {
          'Retry-After': '7',
        }),
      ),
    );
    const error = await sendChat({ session_id: 's', message: 'hi' }).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    const apiError = error as ApiError;
    expect(apiError.code).toBe('RATE_LIMITED');
    expect(apiError.status).toBe(429);
    expect(apiError.retryAfterSeconds).toBe(7);
    expect(apiError.requestId).toBe('req-1');
    expect(apiError.detail('retry_after_seconds')).toBe('7');
  });

  it('falls back to Retry-After header and generic codes', async () => {
    server.use(
      http.get(
        `${API}/api/v1/campaigns`,
        () => new HttpResponse('oops', { status: 503, headers: { 'Retry-After': '3' } }),
      ),
    );
    const error = (await listCampaigns().catch((e: unknown) => e)) as ApiError;
    expect(error.code).toBe('INTERNAL_ERROR');
    expect(error.retryAfterSeconds).toBe(3);
  });

  it('maps network failures and timeouts', async () => {
    server.use(http.get(`${API}/api/v1/clinic`, () => HttpResponse.error()));
    await expect(getClinic()).rejects.toMatchObject({ code: 'NETWORK_ERROR', status: 0 });

    server.use(
      http.get(`${API}/slow`, async () => {
        await delay(200);
        return HttpResponse.json({});
      }),
    );
    await expect(request('/slow', { timeoutMs: 20 })).rejects.toMatchObject({ code: 'TIMEOUT' });
  });
});
