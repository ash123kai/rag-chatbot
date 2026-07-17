import { Factory } from 'lucide-react'
import { GradientText } from '@/components/reactbits/GradientText'
import { DocumentsPanel } from './DocumentsPanel'

export function Sidebar({ documents, totalChunks, loading, onChanged }) {
  return (
    <aside className="flex h-full w-72 shrink-0 flex-col border-r border-border bg-background/70 backdrop-blur">
      <div className="flex h-14 items-center gap-2 border-b border-border px-4">
        <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
          <Factory className="size-4" />
        </div>
        <div className="leading-tight">
          <p className="text-sm font-semibold">
            <GradientText>Factory RAG</GradientText>
          </p>
          <p className="text-[11px] text-muted-foreground">Fault → PLC fix</p>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col p-3">
        <DocumentsPanel
          documents={documents}
          totalChunks={totalChunks}
          loading={loading}
          onChanged={onChanged}
        />
      </div>

      <div className="border-t border-border p-3 text-center text-[11px] text-muted-foreground">
        PLC · SCADA · HMI → Kepware → Ignition
      </div>
    </aside>
  )
}
