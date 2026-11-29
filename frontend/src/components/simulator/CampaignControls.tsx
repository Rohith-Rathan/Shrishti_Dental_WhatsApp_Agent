import { useChat } from '../../state/useChat';
import { Button, Skeleton } from '../ui';
import { CampaignTrigger } from './CampaignTrigger';
import { NewChatButton } from './NewChatButton';
import styles from './Simulator.module.css';

/** Shared trigger list used by both the desktop panel and the mobile sheet. */
export function CampaignControls({ onSent }: { onSent?: () => void }) {
  const { state, loadCampaigns, triggerCampaign, newChat } = useChat();
  const { campaigns, campaignsStatus, sendingCampaignId, sentCampaignId, campaignError } = state;

  const trigger = async (id: string) => {
    const ok = await triggerCampaign(id);
    if (ok) onSent?.();
  };

  return (
    <div className={styles.controls}>
      <p className={styles.help}>
        Send a campaign into this chat as Srishti Dental Clinic, then reply with the buttons in the
        conversation.
      </p>
      {campaignsStatus === 'loading' || campaignsStatus === 'idle' ? (
        <div className={styles.list} aria-busy="true" aria-label="Loading campaigns">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} height={60} style={{ borderRadius: 12 }} />
          ))}
        </div>
      ) : campaignsStatus === 'error' ? (
        <div className={styles.error} role="alert">
          <p>Couldn't load campaigns.</p>
          <Button variant="secondary" size="small" onClick={loadCampaigns}>
            Retry
          </Button>
        </div>
      ) : (
        <div className={styles.list}>
          {campaigns.map((campaign) => (
            <CampaignTrigger
              key={campaign.id}
              campaign={campaign}
              sending={sendingCampaignId === campaign.id}
              sent={sentCampaignId === campaign.id}
              disabled={sendingCampaignId !== null}
              onTrigger={trigger}
            />
          ))}
        </div>
      )}
      {campaignError ? (
        <p className={styles.inlineError} role="alert">
          {campaignError}
        </p>
      ) : null}
      <p className={styles.footnote}>
        All campaigns are fictional demo data, not confirmed clinic offers.
      </p>
      <div className={styles.divider} />
      <NewChatButton onConfirm={newChat} />
    </div>
  );
}
