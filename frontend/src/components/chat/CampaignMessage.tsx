import { Megaphone } from 'lucide-react';
import type { ButtonId } from '../../api/types';
import type { UiMessage } from '../../state/types';
import { MessageBubble } from './MessageBubble';
import { ReplyButtons } from './ReplyButtons';
import styles from './CampaignMessage.module.css';

interface Props {
  message: UiMessage;
  firstInGroup: boolean;
  onTap: (messageId: string, buttonId: ButtonId) => void;
}

/** Campaign as a natural clinic message with its reply buttons attached beneath (FR-007). */
export function CampaignMessage({ message, firstInGroup, onTap }: Props) {
  const campaign = message.campaign;
  if (!campaign) return null;
  const labels = campaign.buttons.map((b) => b.label).join(', ');
  return (
    <MessageBubble
      message={message}
      firstInGroup={firstInGroup}
      srPrefix={`Demo campaign from Srishti Dental Clinic: ${campaign.title}. `}
      header={
        <span className={styles.label} aria-hidden="true">
          <Megaphone size={12} />
          Demo campaign · {campaign.title}
        </span>
      }
      footer={
        <>
          <span className="visually-hidden">Reply options: {labels}.</span>
          <ReplyButtons messageId={message.id} campaign={campaign} onTap={onTap} />
        </>
      }
    />
  );
}
