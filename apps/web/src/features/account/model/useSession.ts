import { useEffect, useState } from 'react'

import { readSession } from '../api/readSession'

export type SessionState = 'checking' | 'signedIn' | 'signedOut' | 'unknown'

const TIMEOUT_MS = 5_000

export function useSession(): SessionState {
  const [state, setState] = useState<SessionState>('checking')

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readSession(signal).then((signedIn) => {
      if (leaving.signal.aborted) return
      setState(signedIn === null ? 'unknown' : signedIn ? 'signedIn' : 'signedOut')
    })
    return () => leaving.abort()
  }, [])

  return state
}
