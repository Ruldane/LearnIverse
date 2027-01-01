import { useEffect, useState } from 'react'

import type { Kind } from '../api/documents'
import { fits, kindOf, opened } from './picture'

export type Page =
  | { step: 'opening' | 'not_a_page' | 'too_large' }
  | { step: 'pdf'; kind: Kind; picture: null }
  | { step: 'picture'; kind: Kind | null; picture: ImageBitmap }

/** What lies on the mat. `file` stays the same: another page is another component. */
export function usePage(file: Blob): Page {
  const [page, setPage] = useState<Page>({ step: 'opening' })
  useEffect(() => {
    let gone = false
    let found: Page | undefined
    void look(file).then((seen) => {
      found = seen
      if (gone) release(seen)
      else setPage(seen)
    })
    return () => {
      gone = true
      if (found) release(found)
    }
  }, [file])
  return page
}

async function look(file: Blob): Promise<Page> {
  const kind = await kindOf(file)
  if (kind === 'application/pdf') {
    return fits(file, kind) ? { step: 'pdf', kind, picture: null } : { step: 'too_large' }
  }
  const picture = await opened(file)
  return picture ? { step: 'picture', kind, picture } : { step: 'not_a_page' }
}

/** A photo that is open can weigh 200 MB. */
function release(page: Page) {
  if (page.step === 'picture') page.picture.close()
}
