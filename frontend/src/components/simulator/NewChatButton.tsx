import { RotateCcw } from 'lucide-react';
import { useState } from 'react';
import { Button } from '../ui';
import styles from './Simulator.module.css';

/** "New chat" with inline confirmation (FR-010). */
export function NewChatButton({ onConfirm }: { onConfirm: () => void }) {
  const [confirming, setConfirming] = useState(false);
  if (!confirming) {
    return (
      <Button
        variant="secondary"
        size="small"
        className={styles.newChat}
        onClick={() => setConfirming(true)}
      >
        <RotateCcw size={14} aria-hidden="true" />
        New chat
      </Button>
    );
  }
  return (
    <div className={styles.confirm} role="group" aria-label="Confirm new chat">
      <p className={styles.confirmText}>Clear this conversation and start fresh?</p>
      <div className={styles.confirmActions}>
        <Button
          variant="primary"
          size="small"
          onClick={() => {
            setConfirming(false);
            onConfirm();
          }}
        >
          Start new chat
        </Button>
        <Button variant="ghost" size="small" onClick={() => setConfirming(false)}>
          Cancel
        </Button>
      </div>
    </div>
  );
}
