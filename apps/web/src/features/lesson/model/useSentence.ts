import { useState } from 'react'

import type { Side } from '../api/lesson'

/** The two gaps of a sentence, in the order of its words. */
type Gaps = readonly [Side | undefined, Side | undefined]

export function useSentence() {
  const [gaps, setGaps] = useState<Gaps>([undefined, undefined])
  const [first, second] = gaps
  return {
    gaps,
    /** The piece of the first gap, once nothing is missing: what the child says. */
    said: first && second ? first : undefined,
    started: Boolean(first ?? second),
    /** Into the first gap that is free, or out of its own. */
    move: (side: Side) => {
      if (first === side) setGaps([undefined, second])
      else if (second === side) setGaps([first, undefined])
      else setGaps(first ? [first, side] : [side, second])
    },
    turnAround: () => setGaps([second, first]),
  }
}
