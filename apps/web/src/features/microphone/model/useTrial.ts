import { useCallback, useEffect, useRef, useState } from 'react'

import { tryIt, type Trial } from './tryIt'
import type { Microphone } from './useMicrophone'

const OPEN: readonly Trial[] = ['asking', 'hearing', 'heard']

/** To see that one is heard. `may` is true once it is certain that an adult allowed it. */
export function useTrial({ allows, take, closed }: Microphone) {
  const [trial, setTrial] = useState<Trial>('closed')
  const [level, setLevel] = useState(0)
  const stopping = useRef<() => void>(undefined)
  const stop = useCallback(() => stopping.current?.(), [])
  const start = useCallback(
    () =>
      take(() => {
        stopping.current = tryIt((now) => {
          setTrial(now)
          if (!OPEN.includes(now)) closed(now === 'takenBack')
        }, setLevel)
        return stopping.current
      }),
    [take, closed],
  )
  useEffect(() => stop, [stop])
  return {
    may: !!allows && allows !== 'nothing',
    open: OPEN.includes(trial),
    trial,
    level,
    start,
    stop,
  }
}
