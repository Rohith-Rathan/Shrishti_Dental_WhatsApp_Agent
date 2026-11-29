import { useEffect } from 'react';
import { ChatScreen } from '../components/chat/ChatScreen';
import { useChat } from '../state/useChat';

export function ChatPage() {
  const { checkService, loadCampaigns } = useChat();

  useEffect(() => {
    document.title = 'Chat · Srishti Dental Clinic (simulated WhatsApp)';
    checkService();
    loadCampaigns();
  }, [checkService, loadCampaigns]);

  return <ChatScreen />;
}
