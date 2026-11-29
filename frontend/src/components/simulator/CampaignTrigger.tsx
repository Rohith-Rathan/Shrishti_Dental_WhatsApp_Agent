import { CalendarDays, Check, ChevronRight, Percent, Stethoscope } from 'lucide-react';
import type { CampaignSummary } from '../../api/types';
import styles from './Simulator.module.css';

const TYPE_META: Record<string, { label: string; Icon: typeof CalendarDays }> = {
  event: { label: 'Event', Icon: CalendarDays },
  discount_offer: { label: 'Discount offer', Icon: Percent },
  consultation_offer: { label: 'Consultation offer', Icon: Stethoscope },
};

const shortDate = new Intl.DateTimeFormat('en-IN', {
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
});
const shortDateYear = new Intl.DateTimeFormat('en-IN', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
});

/** Compact validity like "1–12 Dec 2026" for the slim panel; falls back to the display text. */
function compactValidity(v: CampaignSummary['validity']): string | null {
  if (v.start && v.end) {
    const start = new Date(`${v.start}T00:00:00Z`);
    const end = new Date(`${v.end}T00:00:00Z`);
    const sameMonth =
      start.getUTCMonth() === end.getUTCMonth() && start.getUTCFullYear() === end.getUTCFullYear();
    return sameMonth
      ? `${start.getUTCDate()}–${shortDateYear.format(end)}`
      : `${shortDate.format(start)} – ${shortDateYear.format(end)}`;
  }
  return v.display;
}

interface Props {
  campaign: CampaignSummary;
  sending: boolean;
  sent: boolean;
  disabled: boolean;
  onTrigger: (id: string) => void;
}

export function CampaignTrigger({ campaign, sending, sent, disabled, onTrigger }: Props) {
  const meta = TYPE_META[campaign.type] ?? { label: 'Campaign', Icon: CalendarDays };
  const { Icon } = meta;
  return (
    <button
      type="button"
      className={[styles.trigger, sent ? styles.triggerSent : ''].join(' ')}
      onClick={() => onTrigger(campaign.id)}
      disabled={disabled}
      aria-busy={sending || undefined}
      data-testid={`trigger-${campaign.id}`}
    >
      <span className={styles.triggerIcon} aria-hidden="true">
        <Icon size={18} />
      </span>
      <span className={styles.triggerText}>
        <span className={styles.triggerTitle}>{campaign.title}</span>
        <span className={styles.triggerMeta}>
          {meta.label}
          {compactValidity(campaign.validity) ? ` · ${compactValidity(campaign.validity)}` : ''}
        </span>
      </span>
      <span className={styles.triggerState} aria-hidden="true">
        {sending ? (
          <span className={styles.spinner} />
        ) : sent ? (
          <Check size={18} />
        ) : (
          <ChevronRight size={18} />
        )}
      </span>
      {sending ? <span className="visually-hidden">Sending…</span> : null}
      {sent ? <span className="visually-hidden">Sent to chat</span> : null}
    </button>
  );
}
