import { useState } from 'react'
import { ChevronDown, FileText } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'

/** Collapsible list of the manual excerpts that grounded an answer. */
export function SourceList({ sources }) {
  const [open, setOpen] = useState(false)
  if (!sources?.length) return null

  return (
    <div className="mt-3 border-t border-border/60 pt-2">
      <button
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
      >
        <FileText className="size-3.5" />
        {sources.length} source{sources.length > 1 ? 's' : ''}
        <ChevronDown className={cn('size-3.5 transition-transform', open && 'rotate-180')} />
      </button>

      {open && (
        <ul className="mt-2 space-y-2">
          {sources.map((s, i) => (
            <li key={i} className="rounded-lg border border-border bg-muted/40 p-2.5 text-xs">
              <div className="mb-1 flex items-center justify-between gap-2">
                <span className="truncate font-medium text-foreground">
                  {s.source}
                  {s.page ? ` · p.${s.page}` : ''}
                </span>
                {typeof s.score === 'number' && (
                  <Badge variant="muted" className="tabular-nums">
                    {Math.round(s.score * 100)}%
                  </Badge>
                )}
              </div>
              <p className="leading-relaxed text-muted-foreground">{s.snippet}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
