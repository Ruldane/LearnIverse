import { useEffect, useState } from 'react'

import { readRecords, type LessonRecord } from '../api/records'

const TIMEOUT_MS = 5_000

/** Undefined while asking, null when nothing certain is known. */
export function useRecords(workspaceId: string, profileId: string) {
  const [records, setRecords] = useState<LessonRecord[] | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readRecords(workspaceId, profileId, signal).then((found) => {
      if (!leaving.signal.aborted) setRecords(found)
    })
    return () => leaving.abort()
  }, [workspaceId, profileId])
  return records
}
