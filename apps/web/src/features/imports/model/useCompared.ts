import { useEffect, useState } from 'react'

import { readPage, type Kept } from '../api/documents'
import { compared, type Compared } from './compared'

/** Undefined while asking, null when one of the two did not come: never "nothing changed" by mistake. */
export function useCompared(folder: string, before: Kept, after: Kept) {
  const [known, setKnown] = useState<Compared | null>()
  useEffect(() => {
    const leaving = new AbortController()
    const read = async () => {
      const files = await Promise.all(
        [before, after].map((page) => readPage(folder, page, leaving.signal)),
      )
      const [old, now] = await Promise.all(files.map((file) => file?.content.text()))
      if (leaving.signal.aborted) return
      setKnown(old === undefined || now === undefined ? null : compared(old, now))
    }
    void read()
    return () => leaving.abort()
  }, [folder, before, after])
  return known
}
