import { GradientText } from '@/components/reactbits/GradientText'
import { DocumentsPanel } from './DocumentsPanel'

export function Sidebar({ documents, totalChunks, loading, onChanged }) {
  return (
    <aside className="brand-panel flex h-full w-72 shrink-0 flex-col border-r border-border bg-background/85 backdrop-blur">
      <div className="flex h-16 items-center gap-2 border-b border-border px-4">
        <div className="brand-chip rounded-lg px-1.5 py-1">
          <img src="/jsl-logo.png" alt="Jindal Stainless" className="h-7 w-auto" />
        </div>
        <div className="leading-tight">
          <p className="brand-title text-sm font-semibold">
            <GradientText>JSL Knowledge RAG</GradientText>
          </p>
          <p className="text-[11px] text-muted-foreground">Fault to PLC fix workflow</p>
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
        JSL Process Stack · PLC · SCADA · HMI
      </div>
    </aside>
  )
}
