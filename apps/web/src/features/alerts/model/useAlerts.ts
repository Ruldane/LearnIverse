import { useCallback, useEffect, useState } from 'react'

import { markRead, readBook, type Alert } from '../api/alerts'

export type AlertsState =
  | { step: 'checking' | 'unknown' }
  | { step: 'notOwner'; account: string }
  | { step: 'open'; alerts: Alert[] }

const TIMEOUT_MS = 8_000

async function find(signal: AbortSignal): Promise<AlertsState> {
  const book = await readBook(signal)
  if (!book) return { step: 'unknown' }
  return book.owner
    ? { step: 'open', alerts: book.alerts }
    : { step: 'notOwner', account: book.account }
}

export function useAlerts() {
  const [state, setState] = useState<AlertsState>({ step: 'checking' })

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void find(signal).then((found) => {
      if (!leaving.signal.aborted) setState(found)
    })
    return () => leaving.abort()
  }, [])

  /** The page is read again after: another alert may have come. */
  const mark = useCallback(async (id: string) => {
    if (!(await markRead(id, AbortSignal.timeout(TIMEOUT_MS)))) return false
    setState(await find(AbortSignal.timeout(TIMEOUT_MS)))
    return true
  }, [])

  return { state, mark }
}
