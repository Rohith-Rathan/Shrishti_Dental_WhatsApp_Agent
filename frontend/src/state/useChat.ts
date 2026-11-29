import { useContext } from 'react';
import { ChatContext, type ChatApi } from './chatContext';

export function useChat(): ChatApi {
  const api = useContext(ChatContext);
  if (!api) throw new Error('useChat must be used inside <ChatProvider>');
  return api;
}
