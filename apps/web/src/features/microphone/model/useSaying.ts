import { useCallback, useEffect, useRef, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Pieces } from '../api/understand'
import { sayIt, type Saying } from './sayIt'
import type { Microphone } from './useMicrophone'

const OPEN: readonly Saying[] = ['asking', 'hearing']

/** One answer that is said, for the question of the page. Another question starts from nothing. */
export function useSaying({ allows, take, closed }: Microphone, { first, second }: Pieces) {
  const { locale } = useI18n()
  const [saying, setSaying] = useState<Saying | 'again'>()
  const [level, setLevel] = useState(0)
  const going = useRef<ReturnType<typeof sayIt>>(undefined)

  const begin = useCallback(
    () =>
      take(() => {
        going.current?.leave()
        const now = sayIt(
          { first, second },
          locale,
          (said) => {
            setSaying(said)
            if (!OPEN.includes(said)) closed(said === 'takenBack')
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
    [take, closed, first, second, locale],
  )
  const done = useCallback(() => going.current?.done(), [])
  const refuse = useCallback(() => setSaying('again'), [])
  useEffect(() => () => going.current?.leave(), [])
  const open = !!saying && saying !== 'again' && OPEN.includes(saying)
  return { may: allows === 'answering', open, saying, level, begin, done, refuse }
}
