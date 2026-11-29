import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  getOrCreateSessionId,
  isValidSessionId,
  newClientId,
  rotateSession,
  SESSION_KEY,
} from '../../src/lib/session';

describe('session identity (R8)', () => {
  afterEach(() => vi.restoreAllMocks());

  it('creates a UUID v4 once and reuses it', () => {
    const first = getOrCreateSessionId();
    expect(isValidSessionId(first)).toBe(true);
    expect(localStorage.getItem(SESSION_KEY)).toBe(first);
    expect(getOrCreateSessionId()).toBe(first);
  });

  it('replaces an invalid stored value', () => {
    localStorage.setItem(SESSION_KEY, 'not-a-uuid');
    expect(isValidSessionId(getOrCreateSessionId())).toBe(true);
  });

  it('rotates to a new session', () => {
    const first = getOrCreateSessionId();
    const second = rotateSession();
    expect(second).not.toBe(first);
    expect(localStorage.getItem(SESSION_KEY)).toBe(second);
  });

  it('falls back to memory when storage throws', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    const id = getOrCreateSessionId();
    expect(isValidSessionId(id)).toBe(true);
    expect(getOrCreateSessionId()).toBe(id);
  });

  it('creates client message ids', () => {
    expect(newClientId()).toMatch(/^local_/);
  });
});
