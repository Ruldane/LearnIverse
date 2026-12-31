import { useEffect, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import { readFirstActivity } from '../api/readFirstActivity'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when it cannot be shown. */
export function useFirstActivity(locale: Locale) {
  const [statement, setStatement] = useState<string | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readFirstActivity(locale, signal).then((found) => {
      if (!leaving.signal.aborted) setStatement(found)
    })
    return () => leaving.abort()
  }, [locale])
  return statement
}
