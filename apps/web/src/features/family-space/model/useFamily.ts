import { useCallback, useEffect, useState } from 'react'

import { openFamily, readFamily } from '../api/family'

export type FamilyState = 'checking' | 'none' | 'open' | 'unknown'

const TIMEOUT_MS = 5_000

/** For a person who is signed in. */
export function useFamily() {
  const [state, setState] = useState<FamilyState>('checking')
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readFamily(signal).then((exists) => {
      if (leaving.signal.aborted) return
      setState(exists === null ? 'unknown' : exists ? 'open' : 'none')
    })
    return () => leaving.abort()
  }, [])

  const open = useCallback(async () => {
    setFailed(false)
    const opened = await openFamily(AbortSignal.timeout(TIMEOUT_MS))
    if (opened) setState('open')
    setFailed(!opened)
    return opened
  }, [])

  return { state, failed, open }
}
