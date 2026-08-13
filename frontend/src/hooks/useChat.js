import { useCallback, useRef, useState } from 'react'
import { streamChat } from '@/lib/api'

let counter = 0
const nextId = () => `m${Date.now().toString(36)}-${counter++}`

/**
 * Chat state machine: keeps the message list, streams assistant replies,
 * and exposes send/stop/clear.
 */
export function useChat({ machine = null } = {}) {
  const [messages, setMessages] = useState([])
  const [isStreaming, setIsStreaming] = useState(false)
  const abortRef = useRef(null)

  const stop = useCallback(() => {
    abortRef.current?.abort()
  }, [])

  const clear = useCallback(() => {
    abortRef.current?.abort()
    setMessages([])
  }, [])

  const sendMessage = useCallback(
    async (raw) => {
      const question = (raw || '').trim()
      if (!question || isStreaming) return

      const assistantId = nextId()
      const history = messages.map((m) => ({ role: m.role, content: m.content }))

      setMessages((prev) => [
        ...prev,
        { id: nextId(), role: 'user', content: question },
        { id: assistantId, role: 'assistant', content: '', sources: [], streaming: true },
      ])
      setIsStreaming(true)

      const controller = new AbortController()
      abortRef.current = controller

      const patch = (fn) =>
        setMessages((prev) => prev.map((m) => (m.id === assistantId ? fn(m) : m)))

      await streamChat(
        { question, history, machine },
        {
          signal: controller.signal,
          onSources: (sources) => patch((m) => ({ ...m, sources })),
          onToken: (text) => patch((m) => ({ ...m, content: m.content + text })),
          onError: (err) =>
            patch((m) => ({
              ...m,
              content: m.content || `⚠️ ${err.message}`,
              error: true,
            })),
          onDone: () => {
            patch((m) => ({ ...m, streaming: false }))
            setIsStreaming(false)
            abortRef.current = null
          },
        },
      )
    },
    [messages, isStreaming, machine],
  )

  return { messages, sendMessage, isStreaming, stop, clear }
}
