import { AlertTriangle, Info, Lock, RotateCcw, WifiOff } from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { NOTICE_TEXT } from '../../state/notices';
import type { UiMessage } from '../../state/types';
import styles from './SystemNotice.module.css';

interface ChipProps {
  variant: 'info' | 'warning' | 'error' | 'intro';
  children: ReactNode;
  action?: { label: string; onClick: () => void };
  testId?: string;
}

export function NoticeChip({ variant, children, action, testId }: ChipProps) {
  const Icon =
    variant === 'error'
      ? WifiOff
      : variant === 'warning'
        ? AlertTriangle
        : variant === 'intro'
          ? Lock
          : Info;
  return (
    <div className={styles.row} data-testid={testId}>
      <div className={[styles.chip, styles[variant]].join(' ')}>
        <Icon size={14} aria-hidden="true" className={styles.icon} />
        <span>{children}</span>
        {action ? (
          <button type="button" className={styles.action} onClick={action.onClick}>
            <RotateCcw size={13} aria-hidden="true" />
            {action.label}
          </button>
        ) : null}
      </div>
    </div>
  );
}

function useCountdown(until: number | undefined, onDone?: () => void): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!until) return;
    const timer = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(timer);
  }, [until]);
  const remaining = until ? Math.max(0, Math.ceil((until - now) / 1000)) : 0;
  useEffect(() => {
    if (until && remaining === 0) onDone?.();
  }, [until, remaining, onDone]);
  return remaining;
}

interface Props {
  message: UiMessage;
  onRetryText: (clientId: string) => void;
  onRetryButton: (messageId: string, buttonId: 'interested' | 'not_interested') => void;
  onRateLimitDone: () => void;
}

/** Inline notices from contracts/ui-contract.md §4a (never blocking pop-ups, FR-009). */
export function SystemNotice({ message, onRetryText, onRetryButton, onRateLimitDone }: Props) {
  const notice = message.notice;
  const remaining = useCountdown(
    notice?.code === 'rate_limited' ? notice.until : undefined,
    onRateLimitDone,
  );
  if (!notice) return null;
  switch (notice.code) {
    case 'context_reset':
      return (
        <NoticeChip variant="warning" testId="notice-context-reset">
          {NOTICE_TEXT.context_reset}
        </NoticeChip>
      );
    case 'rate_limited':
      return (
        <NoticeChip
          variant="warning"
          testId="notice-rate-limited"
          action={
            remaining === 0 && notice.retryClientId
              ? { label: 'Retry', onClick: () => onRetryText(notice.retryClientId!) }
              : undefined
          }
        >
          {remaining > 0 ? NOTICE_TEXT.rate_limited(remaining) : 'You can send messages again.'}
        </NoticeChip>
      );
    case 'request_failed':
      return (
        <NoticeChip
          variant="error"
          testId="notice-request-failed"
          action={
            notice.retryClientId
              ? { label: 'Retry', onClick: () => onRetryText(notice.retryClientId!) }
              : undefined
          }
        >
          {NOTICE_TEXT.request_failed}
        </NoticeChip>
      );
    case 'button_failed':
      return (
        <NoticeChip
          variant="error"
          testId="notice-button-failed"
          action={
            notice.retryButton
              ? {
                  label: 'Retry',
                  onClick: () =>
                    onRetryButton(notice.retryButton!.messageId, notice.retryButton!.buttonId),
                }
              : undefined
          }
        >
          {NOTICE_TEXT.button_failed}
        </NoticeChip>
      );
  }
}
