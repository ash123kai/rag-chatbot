import { ArrowUpRight, Sparkles } from 'lucide-react'
import { GradientText } from '@/components/reactbits/GradientText'
import { FadeIn } from '@/components/reactbits/FadeIn'

const EXAMPLES = [
  'Which PLC and drive control the furnace?',
  'What does fault F30024 mean and how do I clear it?',
  'How does the SINAMICS S120 overtemperature protection work?',
  'Furnace overheating — give me the PLC fix in Structured Text',
  'Motor tripped on overcurrent — corrective SCL code',
  'How do I set the PROFIBUS address on the CU320?',
]

/** Shown before any messages: hero + clickable example questions. */
export function EmptyState({ onPick }) {
  return (
    <div className="mx-auto flex h-full w-full max-w-2xl flex-col items-center justify-center px-4 py-10 text-center">
      <FadeIn>
        <div className="mb-4 inline-flex size-14 items-center justify-center rounded-2xl border bg-card shadow-sm">
          <Sparkles className="size-7 text-brand" />
        </div>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
          From fault to <GradientText>PLC fix</GradientText>
        </h1>
        <p className="mx-auto mt-2 max-w-md text-sm text-muted-foreground">
          Ask about your PLCs and drives, look up a fault, or get PLC code to fix an
          issue — grounded in your equipment manuals.
        </p>
      </FadeIn>

      <FadeIn delay={0.1} className="mt-7 w-full">
        <div className="grid gap-2 sm:grid-cols-2">
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              onClick={() => onPick(ex)}
              className="group flex items-center justify-between gap-2 rounded-xl border bg-card px-3.5 py-3 text-left text-sm shadow-sm transition-colors hover:border-brand/40 hover:bg-accent"
            >
              <span className="text-muted-foreground group-hover:text-foreground">{ex}</span>
              <ArrowUpRight className="size-4 shrink-0 text-muted-foreground/50 group-hover:text-brand" />
            </button>
          ))}
        </div>
      </FadeIn>
    </div>
  )
}
