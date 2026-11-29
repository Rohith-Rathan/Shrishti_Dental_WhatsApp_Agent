import type { ReactNode } from 'react';
import { renderWhatsAppText } from '../../lib/format';
import { formatTime } from '../../lib/time';
import type { UiMessage } from '../../state/types';
import { TailIn, TailOut } from '../ui/icons';
import { STATUS_LABEL } from './statusLabels';
import { Ticks } from './Ticks';
import styles from './MessageBubble.module.css';

interface Props {
  message: UiMessage;
  firstInGroup: boolean;
  onRetry?: (id: string) => void;
  header?: ReactNode;
  footer?: ReactNode;
  srPrefix?: string;
}

export function MessageBubble({ message, firstInGroup, onRetry, header, footer, srPrefix }: Props) {
  const outgoing = message.role === 'patient';
  const time = formatTime(message.createdAt);
  const status = outgoing ? message.status : undefined;
  const label = outgoing
    ? `Sent ${time}${status ? `, ${STATUS_LABEL[status]}` : ''}`
    : `Received ${time}`;

  return (
    <div
      className={[
        styles.row,
        outgoing ? styles.out : styles.in,
        firstInGroup ? styles.first : '',
      ].join(' ')}
      data-testid={outgoing ? 'bubble-out' : 'bubble-in'}
      data-kind={message.kind}
    >
      <div className={styles.bubbleWrap}>
        <div className={[styles.bubble, footer ? styles.withFooter : ''].join(' ')}>
          {firstInGroup ? (
            outgoing ? (
              <TailOut className={styles.tailOut} />
            ) : (
              <TailIn className={styles.tailIn} />
            )
          ) : null}
          {header}
          {srPrefix ? <span className="visually-hidden">{srPrefix}</span> : null}
          <span className={styles.text}>{renderWhatsAppText(message.text)}</span>
          <span className={styles.meta} aria-label={label} role="img">
            <time dateTime={message.createdAt} aria-hidden="true">
              {time}
            </time>
            {status ? <Ticks status={status} /> : null}
          </span>
        </div>
        {footer}
      </div>
      {status === 'failed' && onRetry ? (
        <button type="button" className={styles.retry} onClick={() => onRetry(message.id)}>
          Not sent. Tap to retry
        </button>
      ) : null}
    </div>
  );
}
