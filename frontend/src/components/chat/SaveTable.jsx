import { useState } from 'react'
import { Check, Database, Loader2, X } from 'lucide-react'
import { extractTable, saveParameterTable } from '@/lib/api'
import { Button } from '@/components/ui/button'

/**
 * "Grow from queries": turn an assistant answer into a saved semantic-layer
 * parameter table. Extract (LLM) -> preview/edit -> save to MongoDB.
 */
export function SaveTable({ text, machines, activeMachine, onSaved }) {
  const machineCode = activeMachine || (machines.length === 1 ? machines[0].code : null)
  const [status, setStatus] = useState('idle') // idle|extracting|preview|saving|saved|error
  const [table, setTable] = useState(null)
  const [error, setError] = useState('')

  const start = async () => {
    if (!machineCode) {
      setError('Pick a machine in the header first.')
      setStatus('error')
      return
    }
    setStatus('extracting')
    setError('')
    try {
      setTable(await extractTable({ machineCode, text }))
      setStatus('preview')
    } catch (e) {
      setError(e.message)
      setStatus('error')
    }
  }

  const save = async () => {
    setStatus('saving')
    try {
      await saveParameterTable(table)
      setStatus('saved')
      onSaved?.()
    } catch (e) {
      setError(e.message)
      setStatus('error')
    }
  }

  if (status === 'saved') {
    return (
      <div className="mt-3 inline-flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400">
        <Check className="size-3.5" />
        Saved “{table?.name}” to {table?.machine_code} ({table?.attributes?.length || 0} attributes)
      </div>
    )
  }

  if (status === 'idle' || (status === 'error' && !table)) {
    return (
      <div className="mt-3">
        <button
          onClick={start}
          className="inline-flex items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground"
        >
          <Database className="size-3.5" />
          Save to semantic layer
        </button>
        {status === 'error' && <span className="ml-2 text-xs text-destructive">{error}</span>}
      </div>
    )
  }

  if (status === 'extracting') {
    return (
      <div className="mt-3 inline-flex items-center gap-1.5 text-xs text-muted-foreground">
        <Loader2 className="size-3.5 animate-spin" />
        Structuring table…
      </div>
    )
  }

  // preview / saving
  return (
    <div className="mt-3 rounded-lg border border-border bg-muted/40 p-3 text-xs">
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-1.5 font-medium">
          <Database className="size-3.5 shrink-0" />
          <input
            value={table.name}
            onChange={(e) => setTable({ ...table, name: e.target.value })}
            className="min-w-0 rounded border border-border bg-background px-1.5 py-0.5 text-xs"
          />
          <span className="shrink-0 text-muted-foreground">→ {table.machine_code}</span>
        </div>
        <button onClick={() => setStatus('idle')} className="text-muted-foreground hover:text-foreground">
          <X className="size-3.5" />
        </button>
      </div>
      <ul className="mb-2 max-h-44 overflow-y-auto">
        {table.attributes.map((a, i) => (
          <li key={i} className="flex justify-between gap-3 border-b border-border/50 py-0.5 last:border-0">
            <span className="min-w-0 truncate">
              {a.name}
              {a.formula ? <span className="text-muted-foreground"> = {a.formula}</span> : null}
            </span>
            {a.unit ? <span className="shrink-0 text-muted-foreground">{a.unit}</span> : null}
          </li>
        ))}
        {!table.attributes.length && <li className="text-muted-foreground">No attributes extracted.</li>}
      </ul>
      {error && <div className="mb-2 text-destructive">{error}</div>}
      <div className="flex gap-2">
        <Button size="sm" onClick={save} disabled={status === 'saving' || !table.attributes.length}>
          {status === 'saving' ? <Loader2 className="size-3.5 animate-spin" /> : <Check className="size-3.5" />}
          Save {table.attributes.length} attributes
        </Button>
        <Button size="sm" variant="ghost" onClick={() => setStatus('idle')}>
          Cancel
        </Button>
      </div>
    </div>
  )
}
