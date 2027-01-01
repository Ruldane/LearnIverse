import { useEffect, useRef, useState } from 'react'

import type { Kept } from '../api/documents'
import { findPages, type Found, type FoundPage, type NotFound } from '../api/search'
import type { useFolder } from './useFolder'

type Said = { is: 'searching' } | { is: NotFound } | ({ is: 'answered' } & Found)

/** One question about one folder. Only the last one counts, and a failure never shows the answer of another. */
export function useSearch(folder: string, { pages, again }: ReturnType<typeof useFolder>) {
  const [said, setSaid] = useState<Said>()
  const leaving = useRef<AbortController>(undefined)
  useEffect(() => () => leaving.current?.abort(), [])

  const search = async (words: string) => {
    leaving.current?.abort()
    if (!/[\p{L}\p{N}]/u.test(words)) return setSaid({ is: 'noWords' })
    const mine = new AbortController()
    leaving.current = mine
    setSaid({ is: 'searching' })
    const answer = await findPages(folder, words, mine.signal)
    if (mine.signal.aborted) return
    if (typeof answer === 'string') return setSaid({ is: answer })
    // Another adult has added a page since this folder was read.
    const known = new Set(pages?.map(({ id }) => id))
    if (answer.found.some((one) => !known.has(one.document_id))) await again()
    if (!mine.signal.aborted) setSaid({ is: 'answered', ...answer })
  }
  const stop = () => {
    leaving.current?.abort()
    setSaid(undefined)
  }

  const answer = said?.is === 'answered' ? said : undefined
  return { said, search, stop, shown: answer && together(answer.found, pages ?? []) }
}

/** The pages that were found, under their document. What was erased since is not there any more. */
function together(found: FoundPage[], pages: Kept[]) {
  const ids = [...new Set(found.map((one) => one.document_id))]
  return ids.flatMap((id) => {
    const page = pages.find((one) => one.id === id)
    return page ? [{ page, found: found.filter((one) => one.document_id === id) }] : []
  })
}
