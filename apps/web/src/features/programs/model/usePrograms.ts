import { useEffect, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import { readPrograms, type Territory } from '../api/programs'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when nothing certain is known. */
export function usePrograms(locale: Locale) {
  const [programs, setPrograms] = useState<Territory[] | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readPrograms(locale, signal).then((found) => {
      if (!leaving.signal.aborted) setPrograms(found)
    })
    return () => leaving.abort()
  }, [locale])
  return programs
}
