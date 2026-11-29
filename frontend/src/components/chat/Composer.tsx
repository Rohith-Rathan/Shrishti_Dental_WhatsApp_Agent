import { Mic, SendHorizontal, Smile } from 'lucide-react';
import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import styles from './Composer.module.css';

export const MAX_MESSAGE_LENGTH = 2000;
const COUNTER_FROM = 1800;

interface Props {
  onSend: (text: string) => boolean;
  pendingFull: boolean;
  rateLimited: boolean;
  onFocus?: () => void;
}

/** Bottom composer (FR-004, FR-006, FR-046, FR-049). Enter sends; Shift+Enter adds a line. */
export function Composer({ onSend, pendingFull, rateLimited, onFocus }: Props) {
  const [text, setText] = useState('');
  const area = useRef<HTMLTextAreaElement>(null);
  const hintId = useId();
  const trimmed = text.trim();
  const blocked = pendingFull || rateLimited;
  const canSend = trimmed.length > 0 && trimmed.length <= MAX_MESSAGE_LENGTH && !blocked;

  // Auto-grow from 1 to 5 lines.
  useEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 5 * 20 + 18)}px`;
  }, [text]);

  // Keep the composer above the on-screen keyboard (T109).
  useEffect(() => {
    const vv = window.visualViewport;
    if (!vv) return;
    const onResize = () => {
      const offset = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
      document.documentElement.style.setProperty('--keyboard-offset', `${offset}px`);
    };
    vv.addEventListener('resize', onResize);
    return () => {
      vv.removeEventListener('resize', onResize);
      document.documentElement.style.removeProperty('--keyboard-offset');
    };
  }, []);

  const submit = () => {
    if (!canSend) return;
    if (onSend(trimmed)) {
      setText('');
      area.current?.focus();
    }
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  };

  const hint = rateLimited
    ? 'Sending is paused for a few seconds.'
    : pendingFull
      ? 'Please wait for a reply.'
      : null;

  return (
    <form
      className={styles.composer}
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <span className={styles.emoji} aria-hidden="true">
        <Smile size={24} />
      </span>
      <div className={styles.field}>
        <label className="visually-hidden" htmlFor={`${hintId}-input`}>
          Type a message
        </label>
        <textarea
          id={`${hintId}-input`}
          ref={area}
          className={styles.input}
          rows={1}
          placeholder="Type a message"
          value={text}
          maxLength={MAX_MESSAGE_LENGTH}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
          onFocus={onFocus}
          aria-describedby={hint ? hintId : undefined}
          enterKeyHint="send"
          autoComplete="off"
        />
        {text.length >= COUNTER_FROM ? (
          <span className={styles.counter} aria-live="polite">
            {text.length}/{MAX_MESSAGE_LENGTH}
          </span>
        ) : null}
        {hint ? (
          <span id={hintId} className={styles.hint} role="status">
            {hint}
          </span>
        ) : null}
      </div>
      <button
        type="submit"
        className={styles.send}
        disabled={!canSend}
        aria-label="Send message"
        data-testid="send-button"
      >
        {trimmed ? (
          <SendHorizontal size={22} aria-hidden="true" />
        ) : (
          <Mic size={22} aria-hidden="true" />
        )}
      </button>
    </form>
  );
}
