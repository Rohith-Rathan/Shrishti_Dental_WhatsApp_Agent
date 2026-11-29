import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { renderWhatsAppText } from '../../src/lib/format';
import { dayLabel, formatClockTime, isSameLocalDay, todayInClinicTz } from '../../src/lib/time';

describe('renderWhatsAppText (FR-052)', () => {
  it('renders bold, italic, bullets and line breaks', () => {
    const { container } = render(
      <p>{renderWhatsAppText('*Hours*\n_IST_ times\n• Mon: closed\n• Tue: 9-8')}</p>,
    );
    expect(container.querySelector('strong')?.textContent).toBe('Hours');
    expect(container.querySelector('em')?.textContent).toBe('IST');
    expect(container.querySelectorAll('.wa-bullet')).toHaveLength(2);
    expect(container.querySelectorAll('br').length).toBeGreaterThanOrEqual(2);
  });

  it('never renders HTML from text', () => {
    const { container } = render(<p>{renderWhatsAppText('<script>alert(1)</script><b>x</b>')}</p>);
    expect(container.querySelector('script')).toBeNull();
    expect(container.querySelector('b')).toBeNull();
    expect(container.textContent).toBe('<script>alert(1)</script><b>x</b>');
  });
});

describe('time helpers (FR-053)', () => {
  it('formats clinic wall-clock times', () => {
    expect(formatClockTime('09:00')).toBe('9:00 AM');
    expect(formatClockTime('20:00')).toBe('8:00 PM');
    expect(formatClockTime('12:30')).toBe('12:30 PM');
    expect(formatClockTime('00:15')).toBe('12:15 AM');
  });

  it('computes today in India time', () => {
    // 2026-11-30 20:00 UTC is already Tuesday 1 Dec 01:30 in IST.
    expect(todayInClinicTz(new Date('2026-11-30T20:00:00Z'))).toBe('Tuesday');
  });

  it('labels days', () => {
    const now = new Date('2026-11-29T12:00:00');
    expect(dayLabel('2026-11-29T08:00:00', now)).toBe('Today');
    expect(dayLabel('2026-11-28T08:00:00', now)).toBe('Yesterday');
    expect(dayLabel('2026-11-20T08:00:00', now)).toMatch(/2026/);
    expect(isSameLocalDay('2026-11-29T01:00:00', '2026-11-29T23:00:00')).toBe(true);
  });
});
