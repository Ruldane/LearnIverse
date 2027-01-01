import { useEffect, useState } from 'react'

import { readToday, type UsedToday } from '../api/today'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when nothing certain is known. */
export function useToday(workspaceId: string, profileId: string) {
  const [today, setToday] = useState<UsedToday | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readToday(workspaceId, profileId, signal).then((found) => {
      if (!leaving.signal.aborted) setToday(found)
    })
    return () => leaving.abort()
  }, [workspaceId, profileId])
  return today
}
