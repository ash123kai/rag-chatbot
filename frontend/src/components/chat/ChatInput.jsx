import { useEffect, useRef, useState } from 'react'
import { ArrowUp, Square } from 'lucide-react'
import { Button } from '@/components/ui/button'

/** Auto-growing composer. Enter sends, Shift+Enter inserts a newline. */
export function ChatInput({ onSend, onStop, isStreaming }) {
  const [value, setValue] = useState('')
  const ref = useRef(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`
  }, [value])

  const submit = () => {
    const v = value.trim()
    if (!v || isStreaming) return
    onSend(v)
    setValue('')
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="mx-auto w-full max-w-3xl px-4 pb-4">
      <div className="relative flex items-end gap-2 rounded-2xl border border-input bg-card p-2 shadow-sm transition focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/40">
        <textarea
          ref={ref}
          rows={1}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Ask anything — a fault, how something works, or request PLC code…"
          className="max-h-[200px] flex-1 resize-none bg-transparent px-2 py-1.5 text-sm outline-none placeholder:text-muted-foreground"
        />
        {isStreaming ? (
          <Button
            size="icon"
            variant="secondary"
            onClick={onStop}
            title="Stop generating"
            className="rounded-xl"
          >
            <Square className="size-4" />
          </Button>
        ) : (
          <Button
            size="icon"
            onClick={submit}
            disabled={!value.trim()}
            title="Send"
            className="rounded-xl"
          >
            <ArrowUp className="size-4" />
          </Button>
        )}
      </div>
      <p className="mt-1.5 text-center text-[11px] text-muted-foreground">
        Generated code is grounded in your manuals — review before deploying to live equipment.
      </p>
    </div>
  )
}
