import { cn } from '@/lib/utils'

/**
 * reactbits-style animated gradient text.
 * Colors come from the --brand / --brand-2 theme tokens.
 */
export function GradientText({ children, className }) {
  return (
    <span
      className={cn(
        'animate-gradient bg-clip-text text-transparent',
        'bg-[linear-gradient(90deg,var(--brand),var(--brand-2),var(--brand))] bg-[length:200%_auto]',
        className,
      )}
    >
      {children}
    </span>
  )
}
