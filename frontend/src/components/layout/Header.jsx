import { Cpu, Moon, PanelLeft, Sun, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

function StatusDot({ health }) {
  const ok = health?.status === 'ok'
  const llm = health?.llm_configured
  const label = !health ? 'Connecting…' : !ok ? 'Backend offline' : llm ? 'Connected' : 'No API key'
  const color = !health
    ? 'bg-muted-foreground'
    : !ok
      ? 'bg-destructive'
      : llm
        ? 'bg-emerald-500'
        : 'bg-amber-500'
  return (
    <span className="mr-1 hidden items-center gap-1.5 text-xs text-muted-foreground sm:flex" title={label}>
      <span className={cn('size-2 rounded-full', color)} />
      {label}
    </span>
  )
}

export function Header({ health, theme, onToggleTheme, onToggleSidebar, onClear, canClear }) {
  return (
    <header className="flex h-14 shrink-0 items-center gap-2 border-b border-border bg-background/70 px-3 backdrop-blur">
      <Button variant="ghost" size="icon" className="lg:hidden" onClick={onToggleSidebar} title="Menu">
        <PanelLeft className="size-4" />
      </Button>

      <div className="flex min-w-0 items-center gap-2">
        <span className="truncate font-semibold tracking-tight">PLC Fix Assistant</span>
        {health?.model && (
          <Badge variant="muted" className="hidden gap-1 sm:inline-flex">
            <Cpu className="size-3" />
            {health.model}
          </Badge>
        )}
      </div>

      <div className="ml-auto flex items-center gap-1">
        <StatusDot health={health} />
        <Button variant="ghost" size="icon" onClick={onToggleTheme} title="Toggle theme">
          {theme === 'dark' ? <Sun className="size-4" /> : <Moon className="size-4" />}
        </Button>
        <Button variant="ghost" size="icon" onClick={onClear} disabled={!canClear} title="Clear chat">
          <Trash2 className="size-4" />
        </Button>
      </div>
    </header>
  )
}
