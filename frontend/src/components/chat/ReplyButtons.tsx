import { Check, Reply } from 'lucide-react';
import { useId } from 'react';
import type { ButtonId } from '../../api/types';
import type { UiCampaign } from '../../state/types';
import styles from './CampaignMessage.module.css';

interface Props {
  messageId: string;
  campaign: UiCampaign;
  onTap: (messageId: string, buttonId: ButtonId) => void;
}

/** WhatsApp-style quick-reply buttons (UI §4). Locked after one successful choice (FR-008). */
export function ReplyButtons({ messageId, campaign, onTap }: Props) {
  const captionId = useId();
  const locked = Boolean(campaign.selectedButtonId || campaign.pendingButtonId || campaign.expired);
  const selected = campaign.buttons.find((b) => b.id === campaign.selectedButtonId);
  return (
    <div className={styles.buttons} role="group" aria-label={`Reply to ${campaign.title}`}>
      {campaign.buttons.map((button) => {
        const isSelected = campaign.selectedButtonId === button.id;
        const isPending = campaign.pendingButtonId === button.id;
        return (
          <button
            key={button.id}
            type="button"
            className={[styles.button, isSelected ? styles.selected : ''].join(' ')}
            disabled={locked}
            aria-pressed={isSelected}
            aria-busy={isPending || undefined}
            aria-describedby={campaign.expired ? captionId : undefined}
            onClick={() => onTap(messageId, button.id)}
            data-testid={`reply-${button.id}`}
          >
            {isPending ? (
              <span className={styles.spinner} aria-hidden="true" />
            ) : isSelected ? (
              <Check size={16} aria-hidden="true" />
            ) : (
              <Reply size={16} aria-hidden="true" />
            )}
            <span>{button.label}</span>
          </button>
        );
      })}
      {campaign.expired ? (
        <p id={captionId} className={styles.caption}>
          Expired
        </p>
      ) : selected ? (
        <p className={styles.caption} aria-live="polite">
          {campaign.answeredElsewhere
            ? `Answered: ${selected.label}`
            : `You replied: ${selected.label}`}
        </p>
      ) : null}
    </div>
  );
}
