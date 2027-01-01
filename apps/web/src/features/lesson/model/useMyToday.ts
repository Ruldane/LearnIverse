import { useEffect, useState } from 'react'

import { readMyToday, type MyToday } from '../api/today'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when nothing certain is known. */
export function useMyToday() {
  const [today, setToday] = useState<MyToday | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readMyToday(signal).then((found) => {
      if (!leaving.signal.aborted) setToday(found)
    })
    return () => leaving.abort()
  }, [])
  return today
}
