import { describe, expect, it } from 'vitest';
import {
  clearTranscript,
  loadTranscript,
  purgeStaleTranscripts,
  RETENTION_MS,
  saveTranscript,
  transcriptKey,
} from '../../src/state/persistence';
import type { UiMessage } from '../../src/state/types';

const msg = (i: number, extra: Partial<UiMessage> = {}): UiMessage => ({
  id: `m${i}`,
  role: 'patient',
  kind: 'text',
  text: `hello ${i}`,
  createdAt: new Date().toISOString(),
  status: 'read',
  ...extra,
});

describe('transcript persistence (FR-037, FR-064)', () => {
  it('round-trips messages under the documented key', () => {
    saveTranscript('s1', [msg(1)]);
    expect(localStorage.getItem(transcriptKey('s1'))).toContain('hello 1');
    expect(loadTranscript('s1')).toHaveLength(1);
  });

  it('caps stored messages at 100', () => {
    saveTranscript(
      's1',
      Array.from({ length: 130 }, (_, i) => msg(i)),
    );
    const loaded = loadTranscript('s1');
    expect(loaded).toHaveLength(100);
    expect(loaded[0]!.id).toBe('m30');
  });

  it('discards transcripts older than 7 days', () => {
    const old = new Date(Date.now() - RETENTION_MS - 1000);
    saveTranscript('s1', [msg(1)], old);
    expect(loadTranscript('s1')).toEqual([]);
    expect(localStorage.getItem(transcriptKey('s1'))).toBeNull();
  });

  it('marks in-flight messages as failed and unlocks pending buttons on load', () => {
    saveTranscript('s1', [
      msg(1, { status: 'pending' }),
      msg(2, { status: 'delivered' }),
      msg(3, {
        role: 'clinic',
        kind: 'campaign',
        status: undefined,
        campaign: { id: 'c', title: 'C', buttons: [], pendingButtonId: 'interested' },
      }),
    ]);
    const [a, b, c] = loadTranscript('s1');
    expect(a!.status).toBe('failed');
    expect(b!.status).toBe('failed');
    expect(c!.campaign!.pendingButtonId).toBeUndefined();
  });

  it('ignores corrupt data and clears on request', () => {
    localStorage.setItem(transcriptKey('s2'), '{not json');
    expect(loadTranscript('s2')).toEqual([]);
    saveTranscript('s3', [msg(1)]);
    clearTranscript('s3');
    expect(loadTranscript('s3')).toEqual([]);
  });

  it('purges stale transcripts of other sessions', () => {
    saveTranscript('fresh', [msg(1)]);
    saveTranscript('stale', [msg(1)], new Date(Date.now() - RETENTION_MS - 5000));
    purgeStaleTranscripts();
    expect(localStorage.getItem(transcriptKey('stale'))).toBeNull();
    expect(localStorage.getItem(transcriptKey('fresh'))).not.toBeNull();
  });
});
