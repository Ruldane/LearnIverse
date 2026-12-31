import { useEffect, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Locale } from '../../../shared/i18n/locale'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when it cannot be shown. `read` stays the same function. */
export function useDocument<Document>(
  read: (locale: Locale, signal: AbortSignal) => Promise<Document | null>,
) {
  const { locale } = useI18n()
  const [document, setDocument] = useState<Document | null>()
  useEffect(() => {
    const leaving = new AbortController()
    void read(locale, AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])).then(
      (found) => {
        if (!leaving.signal.aborted) setDocument(found)
      },
    )
    return () => leaving.abort()
  }, [read, locale])
  return document
}
