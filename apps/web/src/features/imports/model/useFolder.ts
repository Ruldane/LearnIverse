import { useCallback, useEffect, useRef, useState } from 'react'

import { readFolder, type Kept } from '../api/documents'

/**
 * What is kept for one child: undefined while asking, null when nothing certain is known.
 * Each answer carries its folder, so what is known of one child is never shown for another.
 */
export function useFolder(folder: string) {
  const [known, setKnown] = useState<{ of: string; pages: Kept[] | null }>()
  /** Only the last question counts: an older answer does not know what was changed since. */
  const last = useRef(0)
  const read = useRef('')

  const again = useCallback(
    async (leaving?: AbortSignal) => {
      last.current += 1
      const mine = last.current
      const pages = await readFolder(folder, leaving)
      if (leaving?.aborted || mine !== last.current) return
      if (pages) read.current = folder
      // What was known stays when nothing better comes.
      if (pages || read.current !== folder) setKnown({ of: folder, pages })
    },
    [folder],
  )

  useEffect(() => {
    const leaving = new AbortController()
    void again(leaving.signal)
    return () => leaving.abort()
  }, [again])

  /** After a change that the server confirmed. A folder that was never read is read now. */
  const change = useCallback(
    (to: (before: Kept[]) => Kept[]) => {
      if (read.current !== folder) return void again()
      last.current += 1
      setKnown((before) => ({ of: folder, pages: to(before?.pages ?? []) }))
    },
    [folder, again],
  )

  return { pages: known?.of === folder ? known.pages : undefined, again, change }
}
