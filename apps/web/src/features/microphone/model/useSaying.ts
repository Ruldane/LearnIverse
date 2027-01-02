import { useCallback, useEffect, useRef, useState } from 'react'

import type { Listening } from '../api/understand'
import { sayIt, type Saying } from './sayIt'
import type { Microphone } from './useMicrophone'

const isOpen = (saying: unknown) => saying === 'asking' || saying === 'hearing'

/** One thing that is said, for the question of the page. `listening` changes with the question. */
export function useSaying<Answer extends string>(
  { allows, take, closed }: Microphone,
  listening: Listening<Answer>,
) {
  const [saying, setSaying] = useState<Saying<Answer> | 'again'>()
  const [level, setLevel] = useState(0)
  const going = useRef<ReturnType<typeof sayIt>>(undefined)

  const begin = useCallback(
    () =>
      take(() => {
        going.current?.leave()
        const now = sayIt(
          listening,
          (said) => {
            setSaying(said)
            if (!isOpen(said)) closed(said === 'takenBack')
          },
          setLevel,
        )
        going.current = now
        return () => {
          now.leave()
          // Nobody waits for it any more.
          setSaying((before) => (before === 'understanding' ? undefined : before))
        }
      }),
    [take, closed, listening],
  )
  const done = useCallback(() => going.current?.done(), [])
  const refuse = useCallback(() => setSaying('again'), [])
  useEffect(() => () => going.current?.leave(), [])
  return {
    may: allows === 'answering',
    open: isOpen(saying),
    /** What happens, until something was understood. */
    moment: typeof saying === 'object' ? undefined : saying,
    understood: typeof saying === 'object' ? saying.heard : undefined,
    level,
    begin,
    done,
    refuse,
  }
}
