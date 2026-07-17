import { motion } from 'motion/react'

/** reactbits-style fade/slide-in wrapper. */
export function FadeIn({ children, className, delay = 0, y = 8 }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay, ease: 'easeOut' }}
    >
      {children}
    </motion.div>
  )
}
