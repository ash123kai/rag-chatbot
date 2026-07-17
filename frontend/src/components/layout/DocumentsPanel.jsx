import { useRef, useState } from 'react'
import { Database, FileText, Loader2, Trash2, Upload } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { deleteDocument, uploadDocument } from '@/lib/api'

/** Sidebar panel: drag-drop / pick PDFs to ingest, and manage indexed manuals. */
export function DocumentsPanel({ documents, totalChunks, loading, onChanged }) {
  const inputRef = useRef(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)

  const handleFiles = async (fileList) => {
    const pdfs = [...fileList].filter((f) => f.name.toLowerCase().endsWith('.pdf'))
    if (!pdfs.length) {
      setError('Please choose PDF files.')
      return
    }
    setBusy(true)
    setError('')
    try {
      for (const file of pdfs) await uploadDocument(file)
      await onChanged?.()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDrag(false)
    handleFiles(e.dataTransfer.files)
  }

  const remove = async (source) => {
    setBusy(true)
    setError('')
    try {
      await deleteDocument(source)
      await onChanged?.()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-center justify-between px-1 pb-2">
        <span className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          Manuals
        </span>
        <span className="inline-flex items-center gap-1 text-[11px] text-muted-foreground">
          <Database className="size-3" />
          {totalChunks} chunks
        </span>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDrag(true)
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={onDrop}
        className={cn(
          'rounded-xl border border-dashed p-4 text-center transition-colors',
          drag ? 'border-brand bg-accent' : 'border-border',
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          multiple
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />
        {busy ? (
          <Loader2 className="mx-auto size-5 animate-spin text-brand" />
        ) : (
          <Upload className="mx-auto size-5 text-muted-foreground" />
        )}
        <p className="mt-2 text-xs text-muted-foreground">
          {busy ? 'Indexing…' : 'Drop manual PDFs here'}
        </p>
        <Button
          variant="outline"
          size="sm"
          className="mt-2"
          disabled={busy}
          onClick={() => inputRef.current?.click()}
        >
          Choose files
        </Button>
      </div>

      {error && <p className="mt-2 px-1 text-xs text-destructive">{error}</p>}

      <div className="mt-3 min-h-0 flex-1 overflow-y-auto">
        {loading ? (
          <p className="px-1 text-xs text-muted-foreground">Loading…</p>
        ) : documents.length === 0 ? (
          <p className="px-1 text-xs text-muted-foreground">No manuals indexed yet.</p>
        ) : (
          <ul className="space-y-1.5">
            {documents.map((d) => (
              <li
                key={d.source}
                className="group flex items-center gap-2 rounded-lg border border-border bg-card px-2.5 py-2"
              >
                <FileText className="size-4 shrink-0 text-brand" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-medium" title={d.source}>
                    {d.source}
                  </p>
                  <p className="text-[11px] text-muted-foreground">
                    {d.pages} pages · {d.chunks} chunks
                  </p>
                </div>
                <button
                  onClick={() => remove(d.source)}
                  title="Remove manual"
                  disabled={busy}
                  className="text-muted-foreground opacity-0 transition-opacity hover:text-destructive group-hover:opacity-100"
                >
                  <Trash2 className="size-3.5" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
