import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { resetWarmup } from '../src/api/health';
import { ChatPage } from '../src/pages/ChatPage';
import { LandingPage } from '../src/pages/LandingPage';
import { ChatProvider } from '../src/state/ChatProvider';
import { MOBILE_QUERY } from '../src/lib/media';

export function renderApp(route = '/chat') {
  resetWarmup();
  const user = userEvent.setup();
  const utils = render(
    <MemoryRouter initialEntries={[route]}>
      <ChatProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/chat" element={<ChatPage />} />
        </Routes>
      </ChatProvider>
    </MemoryRouter>,
  );
  return { user, ...utils };
}

export function mockViewport(mobile: boolean) {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    configurable: true,
    value: (query: string) => ({
      matches: mobile && query === MOBILE_QUERY,
      media: query,
      onchange: null,
      addEventListener: () => {},
      removeEventListener: () => {},
      addListener: () => {},
      removeListener: () => {},
      dispatchEvent: () => false,
    }),
  });
}
