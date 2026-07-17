import { Bot, User } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Markdown } from './Markdown'
import { SourceList } from './SourceList'
import { TypingDots } from './TypingDots'

/** One chat row: avatar + bubble. Assistant bubbles render markdown + sources. */
export function ChatMessage({ message }) {
  const isUser = message.role === 'user'

  return (
    <div className={cn('flex gap-3', isUser && 'flex-row-reverse')}>
      <div
        className={cn(
          'flex size-8 shrink-0 items-center justify-center rounded-full border shadow-sm',
          isUser
            ? 'border-transparent bg-primary text-primary-foreground'
            : 'bg-card text-brand',
        )}
      >
        {isUser ? <User className="size-4" /> : <Bot className="size-4" />}
      </div>

      <div className={cn('flex min-w-0 max-w-[min(80ch,85%)] flex-col', isUser && 'items-end')}>
        <div
          className={cn(
            'rounded-2xl px-4 py-2.5 shadow-sm',
            isUser
              ? 'rounded-tr-sm bg-primary text-primary-foreground'
              : 'w-full rounded-tl-sm border border-border bg-card',
            message.error && 'border-destructive/50',
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap text-sm leading-relaxed">{message.content}</p>
          ) : message.content ? (
            <div className="msg-content">
              <Markdown>{message.content}</Markdown>
              {message.streaming && <span className="blink ml-0.5 text-brand">▍</span>}
            </div>
          ) : (
            <TypingDots />
          )}

          {!isUser && <SourceList sources={message.sources} />}
        </div>
      </div>
    </div>
  )
}
