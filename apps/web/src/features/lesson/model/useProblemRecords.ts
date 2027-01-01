import { useEffect, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import { readProblemRecords, type ProblemRecord } from '../api/problem-records'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when nothing certain is known. */
export function useProblemRecords(workspaceId: string, profileId: string, locale: Locale) {
  const [records, setRecords] = useState<ProblemRecord[] | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readProblemRecords(workspaceId, profileId, locale, signal).then((found) => {
      if (!leaving.signal.aborted) setRecords(found)
    })
    return () => leaving.abort()
  }, [workspaceId, profileId, locale])
  return records
}
