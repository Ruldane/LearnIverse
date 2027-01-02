import { useEffect, useState } from 'react'

import { readDrawn, readPage, type Kept } from '../api/documents'
import { opened } from './picture'

/** Undefined while it comes, null when it cannot be opened now, 'none' when it is certain that there is none. */
export type Seen = ImageBitmap | 'none' | null | undefined

/** The picture of a kept photo, or of one page of the text that was read in a PDF. */
export function useKeptPicture(
  folder: string,
  page: Kept,
  drawn?: { reading: string; at: number },
): Seen {
  const [picture, setPicture] = useState<Seen>()
  const { reading, at } = drawn ?? {}
  useEffect(() => {
    const leaving = new AbortController()
    let found: ImageBitmap | null = null
    const show = async () => {
      if (page.kind === 'text/plain') return 'none'
      const file =
        page.kind === 'application/pdf' && reading !== undefined && at !== undefined
          ? await readDrawn(folder, page, reading, at, leaving.signal)
          : (await readPage(folder, page, leaving.signal))?.content
      if (file === 'none') return 'none'
      return (found = file ? await opened(file) : null)
    }
    void show().then((seen) => {
      if (leaving.signal.aborted) found?.close()
      else setPicture(seen)
    })
    return () => {
      leaving.abort()
      found?.close()
    }
  }, [folder, page, reading, at])
  return picture
}
