import { fireEvent, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { mockViewport, renderApp } from '../utils';

describe('mobile CampaignSheet (US5, FR-014, UI §3)', () => {
  beforeEach(() => mockViewport(true));
  afterEach(() => mockViewport(false));

  it('opens from the header Demo button as a modal dialog with focus inside', async () => {
    const { user } = renderApp();
    expect(screen.queryByTestId('simulation-panel')).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Open demo campaigns' }));
    const sheet = screen.getByRole('dialog', { name: 'Campaign simulator' });
    expect(sheet).toHaveAttribute('aria-modal', 'true');
    await waitFor(() => expect(sheet.contains(document.activeElement)).toBe(true));
  });

  it('closes on Escape and returns focus to the Demo button', async () => {
    const { user } = renderApp();
    const demo = screen.getByRole('button', { name: 'Open demo campaigns' });
    await user.click(demo);
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    await waitFor(() => expect(document.activeElement).toBe(demo));
  });

  it('closes on scrim tap and after a campaign is sent', async () => {
    const { user } = renderApp();
    await user.click(screen.getByRole('button', { name: 'Open demo campaigns' }));
    await user.click(screen.getByTestId('sheet-scrim'));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Open demo campaigns' }));
    await user.click(await screen.findByTestId('trigger-free-dental-checkup-camp'));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(await screen.findByText(/hosting a Free Dental Check-up Camp/)).toBeInTheDocument();
  });

  it('closes when the composer is focused so typing is never blocked', async () => {
    const { user } = renderApp();
    await user.click(screen.getByRole('button', { name: 'Open demo campaigns' }));
    fireEvent.focus(screen.getByLabelText('Type a message'));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('traps Tab focus inside the sheet', async () => {
    const { user } = renderApp();
    await user.click(screen.getByRole('button', { name: 'Open demo campaigns' }));
    const sheet = screen.getByRole('dialog');
    await screen.findByTestId('trigger-braces-aligners-consultation');
    for (let i = 0; i < 12; i += 1) await user.tab();
    expect(sheet.contains(document.activeElement)).toBe(true);
    await user.tab({ shift: true });
    expect(sheet.contains(document.activeElement)).toBe(true);
  });
});
