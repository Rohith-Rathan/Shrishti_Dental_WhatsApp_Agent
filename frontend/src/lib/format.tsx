import { Fragment, type ReactNode } from 'react';

/**
 * Safe WhatsApp-style formatter (FR-052): *bold*, _italic_, "• " bullet lines and line breaks.
 * Everything else renders as literal text. Never uses dangerouslySetInnerHTML.
 */
const INLINE = /(\*[^*\n]+\*|_[^_\n]+_)/g;

function renderInline(line: string, keyPrefix: string): ReactNode[] {
  const parts = line.split(INLINE);
  return parts
    .filter((part) => part !== '')
    .map((part, i) => {
      const key = `${keyPrefix}-${i}`;
      if (part.length > 2 && part.startsWith('*') && part.endsWith('*')) {
        return <strong key={key}>{part.slice(1, -1)}</strong>;
      }
      if (part.length > 2 && part.startsWith('_') && part.endsWith('_')) {
        return <em key={key}>{part.slice(1, -1)}</em>;
      }
      return <Fragment key={key}>{part}</Fragment>;
    });
}

export function renderWhatsAppText(text: string): ReactNode {
  const lines = text.split('\n');
  return lines.map((line, i) => {
    const bullet = /^\s*•\s+/.exec(line);
    const content = bullet ? line.slice(bullet[0].length) : line;
    return (
      <Fragment key={i}>
        {bullet ? (
          <span className="wa-bullet">
            <span aria-hidden="true">• </span>
            {renderInline(content, `l${i}`)}
          </span>
        ) : (
          renderInline(content, `l${i}`)
        )}
        {i < lines.length - 1 && !bullet ? <br /> : null}
      </Fragment>
    );
  });
}
