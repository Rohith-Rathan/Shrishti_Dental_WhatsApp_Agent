import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { CampaignMessage } from '../../src/components/chat/CampaignMessage';
import { Composer } from '../../src/components/chat/Composer';
import { MessageBubble } from '../../src/components/chat/MessageBubble';
import { NewChatButton } from '../../src/components/simulator/NewChatButton';
import type { MessageStatus, UiMessage } from '../../src/state/types';

const base: UiMessage = {
  id: 'm1',
  role: 'patient',
  kind: 'text',
  text: 'Hello',
  createdAt: '2026-11-29T10:15:00Z',
};

describe('MessageBubble (FR-004)', () => {
  it.each<MessageStatus>(['pending', 'sent', 'delivered', 'read', 'failed'])(
    'shows the %s tick',
    (status) => {
      render(<MessageBubble message={{ ...base, status }} firstInGroup onRetry={() => {}} />);
      const bubble = screen.getByTestId('bubble-out');
      expect(bubble.querySelector(`[data-status="${status}"]`)).not.toBeNull();
    },
  );

  it('labels the timestamp accessibly and offers retry on failure', async () => {
    const onRetry = vi.fn();
    render(
      <MessageBubble message={{ ...base, status: 'failed' }} firstInGroup onRetry={onRetry} />,
    );
    expect(screen.getByRole('img', { name: /Sent .*not sent/ })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /tap to retry/i }));
    expect(onRetry).toHaveBeenCalledWith('m1');
  });

  it('renders incoming bubbles without ticks', () => {
    render(<MessageBubble message={{ ...base, role: 'clinic' }} firstInGroup={false} />);
    expect(screen.getByTestId('bubble-in').querySelector('[data-status]')).toBeNull();
    expect(screen.getByRole('img', { name: /Received/ })).toBeInTheDocument();
  });
});

describe('Composer (FR-006, FR-046, FR-049)', () => {
  it('disables send when empty, sends on Enter and keeps Shift+Enter as newline', async () => {
    const onSend = vi.fn(() => true);
    const user = userEvent.setup();
    render(<Composer onSend={onSend} pendingFull={false} rateLimited={false} />);
    const input = screen.getByLabelText('Type a message');
    expect(screen.getByTestId('send-button')).toBeDisabled();
    await user.type(input, 'Line one{Shift>}{Enter}{/Shift}line two');
    expect(onSend).not.toHaveBeenCalled();
    await user.keyboard('{Enter}');
    expect(onSend).toHaveBeenCalledWith('Line one\nline two');
    expect(input).toHaveValue('');
  });

  it('shows a counter near the limit and blocks when pending is full or rate-limited', async () => {
    const user = userEvent.setup();
    const { rerender } = render(<Composer onSend={() => true} pendingFull rateLimited={false} />);
    const input = screen.getByLabelText('Type a message');
    fireEvent.change(input, { target: { value: 'x'.repeat(1850) } });
    expect(screen.getByText('1850/2000')).toBeInTheDocument();
    expect(screen.getByTestId('send-button')).toBeDisabled();
    expect(screen.getByRole('status')).toHaveTextContent('Please wait for a reply.');
    rerender(<Composer onSend={() => true} pendingFull={false} rateLimited />);
    expect(screen.getByRole('status')).toHaveTextContent('Sending is paused');
    await user.click(screen.getByTestId('send-button'));
  });
});

describe('CampaignMessage (FR-007, FR-015)', () => {
  const message: UiMessage = {
    id: 'c1',
    role: 'clinic',
    kind: 'campaign',
    text: 'Offer text',
    createdAt: '2026-11-29T10:15:00Z',
    campaign: {
      id: 'camp',
      title: 'Camp',
      buttons: [
        { id: 'interested', label: "I'm Interested", action: 'campaign_interested' },
        { id: 'not_interested', label: 'Not Interested', action: 'campaign_not_interested' },
      ],
    },
  };

  it('renders the demo label and attached buttons, and reports taps', async () => {
    const onTap = vi.fn();
    render(<CampaignMessage message={message} firstInGroup onTap={onTap} />);
    expect(screen.getByText('Demo campaign · Camp')).toBeInTheDocument();
    expect(screen.getByText(/Reply options: I'm Interested, Not Interested/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Not Interested/ }));
    expect(onTap).toHaveBeenCalledWith('c1', 'not_interested');
  });

  it('shows pending, selected and expired states', () => {
    const { rerender } = render(
      <CampaignMessage
        message={{ ...message, campaign: { ...message.campaign!, pendingButtonId: 'interested' } }}
        firstInGroup
        onTap={() => {}}
      />,
    );
    expect(screen.getByTestId('reply-interested')).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByTestId('reply-not_interested')).toBeDisabled();
    rerender(
      <CampaignMessage
        message={{ ...message, campaign: { ...message.campaign!, expired: true } }}
        firstInGroup
        onTap={() => {}}
      />,
    );
    expect(screen.getByText('Expired')).toBeInTheDocument();
  });
});

describe('NewChatButton', () => {
  it('asks for inline confirmation', async () => {
    const onConfirm = vi.fn();
    const user = userEvent.setup();
    render(<NewChatButton onConfirm={onConfirm} />);
    await user.click(screen.getByRole('button', { name: /new chat/i }));
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onConfirm).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: /new chat/i }));
    await user.click(screen.getByRole('button', { name: 'Start new chat' }));
    expect(onConfirm).toHaveBeenCalledOnce();
  });
});
