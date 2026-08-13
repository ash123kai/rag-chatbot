import { useEffect, useRef } from 'react'
import { ChatMessage } from './ChatMessage'
import { EmptyState } from './EmptyState'

/** Scrollable transcript that auto-scrolls to the latest message. */
export function MessageList({ messages, onPickExample, machines = [], activeMachine = null, onSaved }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  if (!messages.length) {
    return <EmptyState onPick={onPickExample} />
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6">
      {messages.map((m) => (
        <ChatMessage
          key={m.id}
          message={m}
          machines={machines}
          activeMachine={activeMachine}
          onSaved={onSaved}
        />
      ))}
      <div ref={bottomRef} />
    </div>
  )
}
