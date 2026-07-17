import { useCallback, useEffect, useState } from 'react'
import { Header } from '@/components/layout/Header'
import { Sidebar } from '@/components/layout/Sidebar'
import { MessageList } from '@/components/chat/MessageList'
import { ChatInput } from '@/components/chat/ChatInput'
import { useChat } from '@/hooks/useChat'
import { useTheme } from '@/hooks/useTheme'
import { getHealth, listDocuments } from '@/lib/api'

export default function App() {
  const { messages, sendMessage, isStreaming, stop, clear } = useChat()
  const { theme, toggle } = useTheme()

  const [health, setHealth] = useState(null)
  const [docs, setDocs] = useState({ documents: [], total_chunks: 0 })
  const [docsLoading, setDocsLoading] = useState(true)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const refreshHealth = useCallback(async () => {
    try {
      setHealth(await getHealth())
    } catch {
      setHealth({ status: 'error' })
    }
  }, [])

  const refreshDocs = useCallback(async () => {
    setDocsLoading(true)
    try {
      setDocs(await listDocuments())
    } catch {
      /* leave previous state */
    } finally {
      setDocsLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshHealth()
    refreshDocs()
  }, [refreshHealth, refreshDocs])

  useEffect(() => {
    const id = setInterval(refreshHealth, 15000)
    return () => clearInterval(id)
  }, [refreshHealth])

  const onDocsChanged = useCallback(async () => {
    await Promise.all([refreshDocs(), refreshHealth()])
  }, [refreshDocs, refreshHealth])

  const sidebarProps = {
    documents: docs.documents,
    totalChunks: docs.total_chunks,
    loading: docsLoading,
    onChanged: onDocsChanged,
  }

  return (
    <div className="app-grid flex h-full">
      {/* Sidebar — desktop */}
      <div className="hidden lg:block">
        <Sidebar {...sidebarProps} />
      </div>

      {/* Sidebar — mobile overlay */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div
            className="absolute inset-0 bg-black/40"
            onClick={() => setSidebarOpen(false)}
          />
          <div className="absolute left-0 top-0 h-full">
            <Sidebar {...sidebarProps} />
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          health={health}
          theme={theme}
          onToggleTheme={toggle}
          onToggleSidebar={() => setSidebarOpen((o) => !o)}
          onClear={clear}
          canClear={messages.length > 0}
        />
        <main className="min-h-0 flex-1 overflow-y-auto">
          <MessageList messages={messages} onPickExample={sendMessage} />
        </main>
        <ChatInput onSend={sendMessage} onStop={stop} isStreaming={isStreaming} />
      </div>
    </div>
  )
}
