import { ArrowUpRight } from 'lucide-react'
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

/** Shown before any messages: JSL-branded hero + clickable example questions. */
export function EmptyState({ onPick }) {
  return (
    <div className="mx-auto flex h-full w-full max-w-2xl flex-col items-center justify-center px-4 py-10 text-center">
      <FadeIn>
        <img src="/jsl-logo.png" alt="Jindal Stainless" className="mx-auto h-12 w-auto" />
        <p className="mt-6 text-[11px] font-semibold uppercase tracking-[0.28em] text-brand">
          Digital Integration Platform
        </p>
        <h1 className="brand-title mt-1.5 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
          From fault to <GradientText>PLC&nbsp;fix</GradientText>
        </h1>
        <p className="mx-auto mt-3 max-w-md text-sm leading-relaxed text-muted-foreground">
          Troubleshoot faults and generate PLC code, grounded in JSL equipment manuals and
          the plant semantic layer.
        </p>
      </FadeIn>

      <FadeIn delay={0.1} className="mt-8 w-full">
        <div className="grid gap-2 sm:grid-cols-2">
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              onClick={() => onPick(ex)}
              className="group flex items-center justify-between gap-2 rounded-lg border border-border bg-card px-3.5 py-3 text-left text-sm shadow-sm transition-colors hover:border-brand/50 hover:bg-accent"
            >
              <span className="text-muted-foreground group-hover:text-foreground">{ex}</span>
              <ArrowUpRight className="size-4 shrink-0 text-muted-foreground/40 group-hover:text-brand" />
            </button>
          ))}
        </div>
      </FadeIn>
    </div>
  )
}
