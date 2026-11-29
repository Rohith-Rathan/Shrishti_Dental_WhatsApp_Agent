/** Anonymous per-browser session identity (R8). */

export const SESSION_KEY = 'srishti.sessionId';

let memoryFallback: string | null = null;

function uuid(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  // RFC 4122 v4 fallback for very old browsers.
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  bytes[6] = (bytes[6]! & 0x0f) | 0x40;
  bytes[8] = (bytes[8]! & 0x3f) | 0x80;
  const hex = [...bytes].map((b) => b.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export function isValidSessionId(value: string | null | undefined): value is string {
  return typeof value === 'string' && UUID_V4.test(value);
}

export function getOrCreateSessionId(): string {
  try {
    const stored = localStorage.getItem(SESSION_KEY);
    if (isValidSessionId(stored)) return stored;
    const fresh = uuid();
    localStorage.setItem(SESSION_KEY, fresh);
    return fresh;
  } catch {
    memoryFallback ??= uuid();
    return memoryFallback;
  }
}

export function rotateSession(): string {
  const fresh = uuid();
  try {
    localStorage.setItem(SESSION_KEY, fresh);
  } catch {
    memoryFallback = fresh;
  }
  return fresh;
}

export function newClientId(): string {
  return `local_${uuid()}`;
}
