import { useCallback, useEffect, useRef, useState } from 'react'

import { mayTry } from '../api/mine'
import { tryIt, type Trial } from './tryIt'

/** The microphone of a child. `may` is true once it is certain that an adult allowed it. */
export function useTrial() {
  const [may, setMay] = useState(false)
  const [trial, setTrial] = useState<Trial>('closed')
  const [level, setLevel] = useState(0)
  const stopping = useRef<() => void>(undefined)

  useEffect(() => {
    const leaving = new AbortController()
    void mayTry(leaving.signal).then((answer) => {
      if (!leaving.signal.aborted) setMay(answer === true)
    })
    return () => {
      leaving.abort()
      stopping.current?.()
    }
  }, [])

  const start = useCallback(() => {
    stopping.current?.()
    stopping.current = tryIt((now) => {
      setTrial(now)
      if (now === 'takenBack') setMay(false)
    }, setLevel)
  }, [])
  const stop = useCallback(() => stopping.current?.(), [])
  return { may, trial, level, start, stop }
}
