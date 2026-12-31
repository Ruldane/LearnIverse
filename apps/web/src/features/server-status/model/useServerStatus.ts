import { useEffect, useState } from 'react'

import { readLiveness } from '../api/readLiveness'

export type ServerState = 'checking' | 'available' | 'unreachable'

const TIMEOUT_MS = 5_000

export function useServerStatus() {
  const [state, setState] = useState<ServerState>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readLiveness(signal).then((live) => {
      if (!leaving.signal.aborted) setState(live ? 'available' : 'unreachable')
    })
    return () => leaving.abort()
  }, [attempt])

  const checkAgain = () => {
    setState('checking')
    setAttempt((count) => count + 1)
  }
  return { state, checkAgain }
}
