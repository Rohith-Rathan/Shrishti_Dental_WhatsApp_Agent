import { ArrowDown } from 'lucide-react';
import { Fragment, useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { isSameLocalDay } from '../../lib/time';
import { NOTICE_TEXT } from '../../state/notices';
import { useChat } from '../../state/useChat';
import type { UiMessage } from '../../state/types';
import { CampaignMessage } from './CampaignMessage';
import { DateSeparator } from './DateSeparator';
import { MessageBubble } from './MessageBubble';
import { NoticeChip, SystemNotice } from './SystemNotice';
import { TypingIndicator } from './TypingIndicator';
import styles from './MessageList.module.css';

const NEAR_BOTTOM_PX = 120;

function isFirstInGroup(messages: UiMessage[], index: number): boolean {
  const current = messages[index]!;
  const previous = messages[index - 1];
  if (!previous || previous.kind === 'system_notice') return true;
  if (current.kind === 'campaign') return true;
  return previous.role !== current.role || !isSameLocalDay(previous.createdAt, current.createdAt);
}

export function MessageList() {
  const { state, retry, tapReplyButton, clearRateLimit, checkService } = useChat();
  const { messages, isTyping, serviceStatus } = state;
  const scroller = useRef<HTMLDivElement>(null);
  const [atBottom, setAtBottom] = useState(true);
  const [unseen, setUnseen] = useState(false);
  const lastCount = useRef(messages.length);

  const scrollToBottom = useCallback((smooth = true) => {
    const el = scroller.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: smooth ? 'smooth' : 'auto' });
    setUnseen(false);
  }, []);

  useLayoutEffect(() => {
    scrollToBottom(false);
  }, [scrollToBottom]);

  useEffect(() => {
    const grew = messages.length > lastCount.current;
    lastCount.current = messages.length;
    const last = messages[messages.length - 1];
    const own = last?.role === 'patient';
    if (atBottom || own) scrollToBottom(true);
    else if (grew) setUnseen(true);
  }, [messages, isTyping, atBottom, scrollToBottom]);

  const onScroll = () => {
    const el = scroller.current;
    if (!el) return;
    const near = el.scrollHeight - el.scrollTop - el.clientHeight < NEAR_BOTTOM_PX;
    setAtBottom(near);
    if (near) setUnseen(false);
  };

  return (
    <div className={styles.wrapper}>
      <div
        ref={scroller}
        className={styles.scroller}
        onScroll={onScroll}
        role="log"
        aria-live="polite"
        aria-relevant="additions"
        aria-label="Conversation with Srishti Dental Clinic"
        tabIndex={0}
        data-testid="message-list"
      >
        <div className={styles.inner}>
          <NoticeChip variant="intro" testId="notice-intro">
            {NOTICE_TEXT.intro}
          </NoticeChip>
          {serviceStatus === 'waking' ? (
            <NoticeChip variant="info" testId="notice-connecting">
              {NOTICE_TEXT.connecting}
            </NoticeChip>
          ) : null}
          {serviceStatus === 'unreachable' ? (
            <NoticeChip
              variant="error"
              testId="notice-unreachable"
              action={{ label: 'Retry', onClick: checkService }}
            >
              {NOTICE_TEXT.unreachable}
            </NoticeChip>
          ) : null}
          {messages.map((message, index) => {
            const previous = messages[index - 1];
            const showDate = !previous || !isSameLocalDay(previous.createdAt, message.createdAt);
            const first = isFirstInGroup(messages, index);
            return (
              <Fragment key={message.id}>
                {showDate ? <DateSeparator iso={message.createdAt} /> : null}
                {message.kind === 'system_notice' ? (
                  <SystemNotice
                    message={message}
                    onRetryText={retry}
                    onRetryButton={tapReplyButton}
                    onRateLimitDone={clearRateLimit}
                  />
                ) : message.kind === 'campaign' ? (
                  <CampaignMessage message={message} firstInGroup={first} onTap={tapReplyButton} />
                ) : (
                  <MessageBubble message={message} firstInGroup={first} onRetry={retry} />
                )}
              </Fragment>
            );
          })}
          {isTyping ? <TypingIndicator /> : null}
        </div>
      </div>
      {unseen ? (
        <button type="button" className={styles.newMessages} onClick={() => scrollToBottom(true)}>
          <ArrowDown size={16} aria-hidden="true" />
          New messages
        </button>
      ) : null}
    </div>
  );
}
