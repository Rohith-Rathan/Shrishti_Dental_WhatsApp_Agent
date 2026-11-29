import { AlertCircle } from 'lucide-react';
import type { MessageStatus } from '../../state/types';
import { ClockIcon, DoubleTick, SingleTick } from '../ui/icons';
import styles from './MessageBubble.module.css';

/** Simulated delivery ticks (DM §4 tick table). */
export function Ticks({ status }: { status: MessageStatus }) {
  switch (status) {
    case 'pending':
      return <ClockIcon className={styles.tickPending} data-status="pending" />;
    case 'sent':
      return <SingleTick className={styles.tick} data-status="sent" />;
    case 'delivered':
      return <DoubleTick className={styles.tick} data-status="delivered" />;
    case 'read':
      return <DoubleTick className={styles.tickRead} data-status="read" />;
    case 'failed':
      return (
        <AlertCircle
          size={15}
          className={styles.tickFailed}
          aria-hidden="true"
          data-status="failed"
        />
      );
  }
}
