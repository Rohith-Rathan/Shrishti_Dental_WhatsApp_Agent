/** Fixed notice texts — contracts/ui-contract.md §4a. */
export const NOTICE_TEXT = {
  intro:
    "You're chatting with Srishti Dental Clinic's automated assistant in a simulated WhatsApp demo. " +
    "Campaign offers here are fictional. Please don't share sensitive personal or medical details. " +
    'This conversation is stored in your browser.',
  connecting: 'Connecting to the clinic assistant…',
  unreachable: "Couldn't reach the clinic assistant.",
  context_reset:
    'Our assistant no longer has the earlier part of this chat. You can keep chatting, but please ' +
    'repeat any details I need.',
  rate_limited: (seconds: number) =>
    `You're sending messages too quickly. Please wait ${seconds} second${seconds === 1 ? '' : 's'}.`,
  request_failed: "Couldn't reach the clinic assistant.",
  button_failed: "Couldn't send your reply.",
} as const;
