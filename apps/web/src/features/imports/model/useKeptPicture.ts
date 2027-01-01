import { useEffect, useState } from 'react'

import { readPage, type Kept } from '../api/documents'
import { opened } from './picture'

/** The picture of a kept page: undefined while it comes, null when it cannot be opened or is a PDF. */
export function useKeptPicture(folder: string, page: Kept): ImageBitmap | null | undefined {
  const pdf = page.kind === 'application/pdf'
  const [picture, setPicture] = useState<ImageBitmap | null>()
  useEffect(() => {
    if (pdf) return
    const leaving = new AbortController()
    let found: ImageBitmap | null = null
    void readPage(folder, page, leaving.signal)
      .then((file) => file && opened(file.content))
      .then((open) => {
        found = open
        if (leaving.signal.aborted) open?.close()
        else setPicture(open)
      })
    return () => {
      leaving.abort()
      found?.close()
    }
  }, [folder, page, pdf])
  return pdf ? null : picture
}
