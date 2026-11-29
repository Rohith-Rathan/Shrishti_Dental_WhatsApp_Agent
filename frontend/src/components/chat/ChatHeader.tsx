import { ArrowLeft, Megaphone } from 'lucide-react';
import avatarUrl from '../../assets/avatar.svg';
import { IconButton } from '../ui';
import styles from './ChatHeader.module.css';

interface Props {
  typing: boolean;
  showDemoButton: boolean;
  demoOpen: boolean;
  onBack: () => void;
  onOpenDemo: () => void;
  demoButtonRef?: React.Ref<HTMLButtonElement>;
}

export function ChatHeader({
  typing,
  showDemoButton,
  demoOpen,
  onBack,
  onOpenDemo,
  demoButtonRef,
}: Props) {
  return (
    <header className={styles.header}>
      <IconButton label="Back to website" onClick={onBack} className={styles.back}>
        <ArrowLeft size={22} aria-hidden="true" />
      </IconButton>
      <img className={styles.avatar} src={avatarUrl} alt="" width={40} height={40} />
      <div className={styles.identity}>
        <h1 className={styles.name}>Srishti Dental Clinic</h1>
        <p className={styles.status} aria-live="off">
          {typing ? <span className={styles.typing}>typing…</span> : 'online'}
        </p>
      </div>
      <span className={styles.pill} title="This is a simulated WhatsApp chat for demonstration">
        Simulated · Demo
      </span>
      {showDemoButton ? (
        <button
          ref={demoButtonRef}
          type="button"
          className={styles.demoButton}
          onClick={onOpenDemo}
          aria-haspopup="dialog"
          aria-expanded={demoOpen}
          aria-label="View Campaigns"
        >
          <Megaphone size={16} aria-hidden="true" />
          <span>View Campaigns</span>
        </button>
      ) : null}
    </header>
  );
}
