import type { ErrorCode, ErrorDetail, ErrorResponse } from './types';

export const DEFAULT_TIMEOUT_MS = 20_000; // FR-050: reply or inline error within 20 s
export const WAKING_TIMEOUT_MS = 60_000; // FR-051 / SC-013: first request while the host wakes

export function apiBaseUrl(): string {
  const raw = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000';
  return raw.replace(/\/+$/, '');
}

export class ApiError extends Error {
  readonly code: ErrorCode;
  readonly status: number;
  readonly requestId?: string;
  readonly details: ErrorDetail[];
  readonly retryAfterSeconds?: number;

  constructor(opts: {
    code: ErrorCode;
    status: number;
    message: string;
    requestId?: string;
    details?: ErrorDetail[];
    retryAfterSeconds?: number;
  }) {
    super(opts.message);
    this.name = 'ApiError';
    this.code = opts.code;
    this.status = opts.status;
    this.requestId = opts.requestId;
    this.details = opts.details ?? [];
    this.retryAfterSeconds = opts.retryAfterSeconds;
  }

  detail(field: string): string | undefined {
    return this.details.find((d) => d.field === field)?.issue;
  }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'DELETE';
  body?: unknown;
  signal?: AbortSignal;
  waking?: boolean;
  timeoutMs?: number;
}

function parseRetryAfter(response: Response, details: ErrorDetail[]): number | undefined {
  const fromDetails = details.find((d) => d.field === 'retry_after_seconds')?.issue;
  const raw = fromDetails ?? response.headers.get('Retry-After');
  const value = raw ? Number.parseInt(raw, 10) : Number.NaN;
  return Number.isFinite(value) && value > 0 ? value : undefined;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const controller = new AbortController();
  const timeoutMs = options.timeoutMs ?? (options.waking ? WAKING_TIMEOUT_MS : DEFAULT_TIMEOUT_MS);
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);
  const onExternalAbort = () => controller.abort();
  options.signal?.addEventListener('abort', onExternalAbort);

  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl()}${path}`, {
      method: options.method ?? 'GET',
      headers: options.body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
  } catch {
    throw new ApiError({
      code: timedOut ? 'TIMEOUT' : 'NETWORK_ERROR',
      status: 0,
      message: timedOut ? 'The request timed out.' : 'Could not reach the server.',
    });
  } finally {
    clearTimeout(timer);
    options.signal?.removeEventListener('abort', onExternalAbort);
  }

  if (response.status === 204) return undefined as T;

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const envelope = (payload as Partial<ErrorResponse> | null)?.error;
    const details = envelope?.details ?? [];
    throw new ApiError({
      code: envelope?.code ?? (response.status >= 500 ? 'INTERNAL_ERROR' : 'INVALID_REQUEST'),
      status: response.status,
      message: envelope?.message ?? `Request failed (${response.status}).`,
      requestId: envelope?.request_id ?? response.headers.get('X-Request-ID') ?? undefined,
      details,
      retryAfterSeconds: parseRetryAfter(response, details),
    });
  }
  return payload as T;
}
