import { X } from 'lucide-react';
import { useEffect, useRef, type KeyboardEvent, type PointerEvent } from 'react';
import { Badge, IconButton } from '../ui';
import { CampaignControls } from './CampaignControls';
import styles from './Simulator.module.css';

interface Props {
  open: boolean;
  onClose: () => void;
}

const FOCUSABLE =
  'button:not([disabled]), [href], input, textarea, [tabindex]:not([tabindex="-1"])';

/** Mobile bottom sheet (UI §3): max 55vh, scrim over the chat only, focus trapped, closes on
 * send / Escape / scrim tap / swipe down / composer focus. */
export function CampaignSheet({ open, onClose }: Props) {
  const sheet = useRef<HTMLDivElement>(null);
  const dragStart = useRef<number | null>(null);

  useEffect(() => {
    if (!open) return;
    const first = sheet.current?.querySelector<HTMLElement>(FOCUSABLE);
    first?.focus();
  }, [open]);

  if (!open) return null;

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Escape') {
      event.stopPropagation();
      onClose();
      return;
    }
    if (event.key !== 'Tab' || !sheet.current) return;
    const items = [...sheet.current.querySelectorAll<HTMLElement>(FOCUSABLE)];
    if (items.length === 0) return;
    const first = items[0]!;
    const last = items[items.length - 1]!;
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  };

  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    dragStart.current = event.clientY;
  };
  const onPointerUp = (event: PointerEvent<HTMLDivElement>) => {
    if (dragStart.current !== null && event.clientY - dragStart.current > 60) onClose();
    dragStart.current = null;
  };

  return (
    <>
      <div
        className={styles.scrim}
        onClick={onClose}
        data-testid="sheet-scrim"
        aria-hidden="true"
      />
      <div
        ref={sheet}
        className={styles.sheet}
        role="dialog"
        aria-modal="true"
        aria-labelledby="sheet-title"
        onKeyDown={onKeyDown}
        data-testid="campaign-sheet"
      >
        <div className={styles.handleArea} onPointerDown={onPointerDown} onPointerUp={onPointerUp}>
          <span className={styles.handle} aria-hidden="true" />
        </div>
        <header className={styles.panelHeader}>
          <h2 id="sheet-title" className={styles.panelTitle}>
            Campaign simulator
          </h2>
          <Badge tone="demo">Demo</Badge>
          <IconButton label="Close demo campaigns" onClick={onClose} className={styles.collapse}>
            <X size={20} aria-hidden="true" />
          </IconButton>
        </header>
        <CampaignControls onSent={onClose} />
      </div>
    </>
  );
}
