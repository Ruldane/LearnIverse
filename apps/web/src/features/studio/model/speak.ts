import type { ReactNode } from 'react'

/** Draws how to say a line aloud, where an adult allowed it. */
export type Speak = (now: {
  passage: { scene: string; turn: number }
  lines: readonly string[]
  say: (place: number) => void
}) => ReactNode
