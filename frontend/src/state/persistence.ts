import { MAX_STORED_MESSAGES, type UiMessage } from './types';

/** Browser transcript storage (DM §4): srishti.chat.v1.<sessionId>; 7-day retention (FR-064). */
export const TRANSCRIPT_PREFIX = 'srishti.chat.v1.';
export const RETENTION_MS = 7 * 24 * 60 * 60 * 1000;

interface StoredTranscript {
  messages: UiMessage[];
  updatedAt: string;
}

export function transcriptKey(sessionId: string): string {
  return `${TRANSCRIPT_PREFIX}${sessionId}`;
}

/** Messages that were in flight when the page closed can no longer complete. */
function settle(message: UiMessage): UiMessage {
  let next = message;
  if (next.status === 'pending' || next.status === 'sent' || next.status === 'delivered') {
    next = { ...next, status: 'failed' };
  }
  if (next.campaign?.pendingButtonId) {
    next = { ...next, campaign: { ...next.campaign, pendingButtonId: undefined } };
  }
  return next;
}

export function loadTranscript(sessionId: string, now: number = Date.now()): UiMessage[] {
  try {
    const raw = localStorage.getItem(transcriptKey(sessionId));
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Partial<StoredTranscript>;
    const updatedAt = parsed.updatedAt ? Date.parse(parsed.updatedAt) : Number.NaN;
    if (
      !Array.isArray(parsed.messages) ||
      !Number.isFinite(updatedAt) ||
      now - updatedAt > RETENTION_MS
    ) {
      localStorage.removeItem(transcriptKey(sessionId));
      return [];
    }
    return parsed.messages
      .filter((m) => m && typeof m.id === 'string' && typeof m.text === 'string')
      .map(settle)
      .slice(-MAX_STORED_MESSAGES);
  } catch {
    return [];
  }
}

export function saveTranscript(
  sessionId: string,
  messages: UiMessage[],
  now: Date = new Date(),
): void {
  try {
    const payload: StoredTranscript = {
      messages: messages.slice(-MAX_STORED_MESSAGES),
      updatedAt: now.toISOString(),
    };
    localStorage.setItem(transcriptKey(sessionId), JSON.stringify(payload));
  } catch {
    /* storage full or unavailable: the chat still works in memory */
  }
}

export function clearTranscript(sessionId: string): void {
  try {
    localStorage.removeItem(transcriptKey(sessionId));
  } catch {
    /* ignore */
  }
}

/** Remove transcripts of other sessions that are past retention. */
export function purgeStaleTranscripts(now: number = Date.now()): void {
  try {
    for (let i = localStorage.length - 1; i >= 0; i -= 1) {
      const key = localStorage.key(i);
      if (!key?.startsWith(TRANSCRIPT_PREFIX)) continue;
      const raw = localStorage.getItem(key);
      const updatedAt = raw
        ? Date.parse((JSON.parse(raw) as StoredTranscript).updatedAt)
        : Number.NaN;
      if (!Number.isFinite(updatedAt) || now - updatedAt > RETENTION_MS)
        localStorage.removeItem(key);
    }
  } catch {
    /* ignore */
  }
}
