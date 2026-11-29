import type { MessageStatus } from '../../state/types';

export const STATUS_LABEL: Record<MessageStatus, string> = {
  pending: 'sending',
  sent: 'sent',
  delivered: 'delivered',
  read: 'read',
  failed: 'not sent',
};
