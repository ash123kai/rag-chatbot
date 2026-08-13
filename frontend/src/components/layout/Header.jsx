import { Cpu, Factory, Moon, PanelLeft, Sun, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

function MachinePicker({ machines, machine, onSelect }) {
  if (!machines?.length) return null
  return (
    <label className="hidden items-center gap-1.5 sm:flex" title="Active machine / PLC">
      <Factory className="size-3.5 text-muted-foreground" />
      <select
        value={machine || ''}
        onChange={(e) => onSelect(e.target.value || null)}
        className="rounded-md border border-border bg-background px-2 py-1 text-xs outline-none focus:ring-1 focus:ring-ring"
      >
        <option value="">Auto (ask if unclear)</option>
        {machines.map((m) => (
          <option key={m.code} value={m.code}>
            {m.code} — {m.name}
          </option>
        ))}
      </select>
    </label>
  )
}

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

export function Header({
  health, theme, onToggleTheme, onToggleSidebar, onClear, canClear,
  machines, machine, onSelectMachine,
}) {
  return (
    <header className="brand-panel flex h-16 shrink-0 items-center gap-2 border-b border-border bg-background/85 px-3 backdrop-blur">
      <Button variant="ghost" size="icon" className="lg:hidden" onClick={onToggleSidebar} title="Menu">
        <PanelLeft className="size-4" />
      </Button>

      <div className="flex min-w-0 items-center gap-2">
        <img
          src="/jsl-logo.png"
          alt="Jindal Stainless"
          className="h-8 w-auto shrink-0 rounded-sm border border-border/70 bg-card/80 px-1.5 py-1"
        />
        <span className="brand-title truncate text-lg font-semibold leading-none text-foreground">
          Plant Copilot
        </span>
        {health?.model && (
          <Badge variant="muted" className="brand-chip hidden gap-1 sm:inline-flex">
            <Cpu className="size-3" />
            {health.model}
          </Badge>
        )}
      </div>

      <div className="ml-auto flex items-center gap-2">
        <MachinePicker machines={machines} machine={machine} onSelect={onSelectMachine} />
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
