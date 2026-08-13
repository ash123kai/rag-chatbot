import { useCallback, useEffect, useState } from 'react'
import { Header } from '@/components/layout/Header'
import { Sidebar } from '@/components/layout/Sidebar'
import { MessageList } from '@/components/chat/MessageList'
import { ChatInput } from '@/components/chat/ChatInput'
import { useChat } from '@/hooks/useChat'
import { useTheme } from '@/hooks/useTheme'
import { getHealth, listDocuments, listMachines } from '@/lib/api'

export default function App() {
  const [machines, setMachines] = useState([])
  const [machine, setMachine] = useState(null) // active machine code, null = auto
  const { messages, sendMessage, isStreaming, stop, clear } = useChat({ machine })
  const { theme, toggle } = useTheme()

  const [health, setHealth] = useState(null)
  const [docs, setDocs] = useState({ documents: [], total_chunks: 0 })
  const [docsLoading, setDocsLoading] = useState(true)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const refreshMachines = useCallback(async () => {
    try {
      setMachines((await listMachines()).machines || [])
    } catch {
      /* semantic layer may be disabled */
    }
  }, [])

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
    refreshMachines()
  }, [refreshHealth, refreshDocs, refreshMachines])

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
    <div className="flex h-full flex-col">
      <div className="brand-accent-bar h-[3px] shrink-0" />
      <div className="app-grid flex min-h-0 flex-1">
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
          machines={machines}
          machine={machine}
          onSelectMachine={setMachine}
        />
        <main className="min-h-0 flex-1 overflow-y-auto px-1 sm:px-2">
          <MessageList
            messages={messages}
            onPickExample={sendMessage}
            machines={machines}
            activeMachine={machine}
            onSaved={refreshMachines}
          />
        </main>
        <ChatInput onSend={sendMessage} onStop={stop} isStreaming={isStreaming} />
        </div>
      </div>
    </div>
  )
}
