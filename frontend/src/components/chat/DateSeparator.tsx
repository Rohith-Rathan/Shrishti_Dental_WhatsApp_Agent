import { dayLabel } from '../../lib/time';
import styles from './MessageList.module.css';

export function DateSeparator({ iso }: { iso: string }) {
  return (
    <div className={styles.dateRow}>
      <span className={styles.dateChip}>{dayLabel(iso)}</span>
    </div>
  );
}
