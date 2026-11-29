import { MessageCircleMore } from 'lucide-react';
import styles from './Landing.module.css';

/** Floating chat button (FR-002). Generic chat glyph — no WhatsApp logo (FR-003). */
export function WhatsAppFab({ onClick }: { onClick: () => void }) {
  return (
    <button
      type="button"
      className={styles.fab}
      onClick={onClick}
      aria-label="Chat on WhatsApp (simulated)"
      title="Chat on WhatsApp (simulated)"
      data-testid="whatsapp-fab"
    >
      <MessageCircleMore size={28} aria-hidden="true" />
      <span className={styles.fabTip} aria-hidden="true">
        Chat on WhatsApp <small>(simulated)</small>
      </span>
    </button>
  );
}
