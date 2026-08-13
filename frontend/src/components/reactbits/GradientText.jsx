import { cn } from '@/lib/utils'

/**
 * Static brand-gradient text using the JSL logo orange. Formal — no animation.
 */
export function GradientText({ children, className }) {
  return (
    <span
      className={cn(
        'bg-gradient-to-b from-[#f29a2e] to-[#d37a1e] bg-clip-text text-transparent',
        className,
      )}
    >
      {children}
    </span>
  )
}
