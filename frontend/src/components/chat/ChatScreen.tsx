import { useRef, type CSSProperties } from 'react';
import { useNavigate } from 'react-router-dom';
import doodleUrl from '../../assets/doodle-pattern.svg';
import { MOBILE_QUERY, TABLET_QUERY, useMediaQuery } from '../../lib/media';
import { pendingCount } from '../../state/chatReducer';
import { MAX_PENDING } from '../../state/types';
import { useChat } from '../../state/useChat';
import { CampaignSheet } from '../simulator/CampaignSheet';
import { SimulationPanel } from '../simulator/SimulationPanel';
import { ChatHeader } from './ChatHeader';
import { Composer } from './Composer';
import { MessageList } from './MessageList';
import styles from './ChatScreen.module.css';

/** Responsive simulator layout (UI §3): desktop side panel, tablet rail, mobile sheet. */
export function ChatScreen() {
  const { state, sendText, setPanelOpen } = useChat();
  const navigate = useNavigate();
  const isMobile = useMediaQuery(MOBILE_QUERY);
  const isTablet = useMediaQuery(TABLET_QUERY);
  const demoButton = useRef<HTMLButtonElement>(null);
  const rateLimited = state.rateLimitedUntil !== null;

  const closeSheet = () => {
    setPanelOpen(false);
    requestAnimationFrame(() => demoButton.current?.focus());
  };

  return (
    <div
      className={styles.page}
      style={{ '--wa-doodle-url': `url("${doodleUrl}")` } as CSSProperties}
    >
      <div className={styles.band} aria-hidden="true" />
      <div className={styles.layout}>
        <section
          className={styles.chat}
          aria-label="Simulated WhatsApp chat with Srishti Dental Clinic"
        >
          <ChatHeader
            typing={state.isTyping}
            showDemoButton={isMobile}
            demoOpen={state.panelOpen}
            onBack={() => navigate('/')}
            onOpenDemo={() => setPanelOpen(true)}
            demoButtonRef={demoButton}
          />
          <MessageList />
          <Composer
            onSend={sendText}
            pendingFull={pendingCount(state.messages) >= MAX_PENDING}
            rateLimited={rateLimited}
            onFocus={() => {
              if (isMobile && state.panelOpen) setPanelOpen(false);
            }}
          />
          {isMobile ? <CampaignSheet open={state.panelOpen} onClose={closeSheet} /> : null}
        </section>
        {!isMobile ? (
          <SimulationPanel
            collapsible={isTablet}
            open={isTablet ? state.panelOpen : true}
            onToggle={() => setPanelOpen(!state.panelOpen)}
          />
        ) : null}
      </div>
    </div>
  );
}
