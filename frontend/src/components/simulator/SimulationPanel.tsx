import { FlaskConical, PanelRightClose, PanelRightOpen } from 'lucide-react';
import { Badge, IconButton } from '../ui';
import { CampaignControls } from './CampaignControls';
import styles from './Simulator.module.css';

interface Props {
  /** Tablet: the panel collapses into a 56px rail that pushes (never overlays) the chat. */
  collapsible?: boolean;
  open?: boolean;
  onToggle?: () => void;
}

/** Slim demo-control panel beside the chat (FR-011, FR-014, FR-015). */
export function SimulationPanel({ collapsible = false, open = true, onToggle }: Props) {
  if (collapsible && !open) {
    return (
      <aside className={styles.rail} aria-label="Campaign simulator (collapsed)">
        <IconButton label="View Campaigns" onClick={onToggle} className={styles.railButton}>
          <PanelRightOpen size={20} aria-hidden="true" />
        </IconButton>
        <span className={styles.railLabel} aria-hidden="true">
          View Campaigns
        </span>
      </aside>
    );
  }
  return (
    <aside className={styles.panel} aria-labelledby="sim-title" data-testid="simulation-panel">
      <header className={styles.panelHeader}>
        <FlaskConical size={18} aria-hidden="true" className={styles.panelIcon} />
        <h2 id="sim-title" className={styles.panelTitle}>
          Campaign simulator
        </h2>
        <Badge tone="demo">Demo</Badge>
        {collapsible ? (
          <IconButton
            label="Collapse demo campaigns"
            onClick={onToggle}
            className={styles.collapse}
          >
            <PanelRightClose size={18} aria-hidden="true" />
          </IconButton>
        ) : null}
      </header>
      <CampaignControls />
    </aside>
  );
}
