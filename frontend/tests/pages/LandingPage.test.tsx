import { screen, within } from '@testing-library/react';
import { http } from 'msw';
import { describe, expect, it } from 'vitest';
import { API, errorResponse } from '../msw/handlers';
import { server } from '../msw/server';
import { renderApp } from '../utils';

describe('LandingPage (US1, FR-001/002/054/055)', () => {
  it('renders clinic data from the API', async () => {
    renderApp('/');
    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: 'Transforming Your Smile, Transforming Your Life.',
      }),
    ).toBeInTheDocument();
    expect(screen.getByText(/Madhapur, Hyderabad · Since 2015/)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Pain Relief' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Dr. A. Manasa' })).toBeInTheDocument();
    expect(screen.getByText('As stated on the clinic website')).toBeInTheDocument();
    const hours = screen
      .getByRole('heading', { name: /Opening hours \(IST\)/ })
      .closest('article')!;
    const monday = within(hours).getByRole('row', { name: /Monday/ });
    expect(monday).toHaveTextContent('Closed');
    expect(within(hours).getByRole('row', { name: /Sunday/ })).toHaveTextContent(
      '11:00 AM – 5:00 PM',
    );
  });

  it('never shows forbidden content (FR-054)', async () => {
    renderApp('/');
    await screen.findByRole('heading', { level: 1 });
    const text = document.body.textContent ?? '';
    for (const forbidden of [
      '12+',
      '8+ years',
      'Vizag',
      'Visakhapatnam',
      '₹',
      'insurance',
      'parking',
      '@',
    ]) {
      expect(text).not.toContain(forbidden);
    }
    expect(text).toContain('not affiliated with WhatsApp or Meta');
  });

  it('shows the minimal fallback hero when the profile fails (FR-055)', async () => {
    server.use(http.get(`${API}/api/v1/clinic`, () => errorResponse(500, 'INTERNAL_ERROR')));
    const { user } = renderApp('/');
    const fallback = await screen.findByTestId('landing-fallback');
    expect(
      within(fallback).getByRole('heading', { name: 'Srishti Dental Clinic' }),
    ).toBeInTheDocument();
    expect(
      within(fallback).getByText('Clinic details are temporarily unavailable.'),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Madhapur/)).not.toBeInTheDocument();
    server.resetHandlers();
    await user.click(within(fallback).getByRole('button', { name: /retry/i }));
    expect(await screen.findByRole('heading', { name: 'Pain Relief' })).toBeInTheDocument();
  });

  it('opens the chat from the floating button and wakes the service (FR-002, FR-051)', async () => {
    let healthCalls = 0;
    server.events.on('request:start', ({ request }) => {
      if (request.url.endsWith('/api/v1/health')) healthCalls += 1;
    });
    const { user } = renderApp('/');
    await screen.findByRole('heading', { level: 1 });
    expect(healthCalls).toBeGreaterThanOrEqual(1);
    await user.click(screen.getByTestId('whatsapp-fab'));
    expect(
      await screen.findByRole('heading', { name: 'Srishti Dental Clinic', level: 1 }),
    ).toBeInTheDocument();
    expect(screen.getByTestId('notice-intro')).toBeInTheDocument();
    server.events.removeAllListeners();
  });
});
