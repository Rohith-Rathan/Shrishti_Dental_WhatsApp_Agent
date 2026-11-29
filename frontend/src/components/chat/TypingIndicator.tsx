import { TailIn } from '../ui/icons';
import styles from './MessageList.module.css';

export function TypingIndicator() {
  return (
    <div className={styles.typingRow} data-testid="typing-indicator">
      <div
        className={styles.typingBubble}
        role="status"
        aria-label="Srishti Dental Clinic is typing"
      >
        <TailIn className={styles.typingTail} />
        <span className={styles.dot} />
        <span className={styles.dot} />
        <span className={styles.dot} />
      </div>
    </div>
  );
}
