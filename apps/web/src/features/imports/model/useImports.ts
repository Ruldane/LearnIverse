import { useCallback, useEffect, useRef, useState } from 'react'

import { askImport, forgetImport, readImports, type Import, type NotDone } from '../api/web'
import type { useFolder } from './useFolder'
import { failedAt, newsOf, type News } from './versions'

const FIRST_WAIT_MS = 1_000
const LONGEST_WAIT_MS = 5_000

const waits = ({ state }: Import) => state === 'queued' || state === 'running'

/**
 * The addresses given for one child: undefined while asking, null when nothing certain is known. They are followed
 * until each one is over. Each answer carries its folder, so nothing passes from one child to another.
 */
export function useImports(folder: string, { pages, again }: ReturnType<typeof useFolder>) {
  const [known, setKnown] = useState<{ of: string; imports: Import[] | null }>()
  const [came, setCame] = useState<{ of: string; news: News }>()
  const [round, setRound] = useState(0)
  /** What waited in the last answer, to tell what came since. */
  const waited = useRef<{ of: string; ids: string[] }>({ of: folder, ids: [] })

  const tell = useCallback(
    (found: Import[] | null) => {
      const before = waited.current.of === folder ? waited.current.ids : []
      // What was known stays when nothing better comes.
      if (!found)
        return setKnown((now) => (now?.of === folder ? now : { of: folder, imports: null }))
      const news = newsOf(found, before)
      if (news) setCame({ of: folder, news })
      waited.current = { of: folder, ids: found.filter(waits).map(({ id }) => id) }
      setKnown({ of: folder, imports: found })
    },
    [folder],
  )

  useEffect(() => {
    const leaving = new AbortController()
    const follow = async () => {
      let wait = FIRST_WAIT_MS
      for (;;) {
        const found = await readImports(folder, leaving.signal)
        if (leaving.signal.aborted) return
        tell(found)
        if (waited.current.of !== folder || !waited.current.ids.length) return
        await new Promise((resolve) => setTimeout(resolve, wait))
        if (leaving.signal.aborted) return
        wait = Math.min(LONGEST_WAIT_MS, wait * 1.5)
      }
    }
    void follow()
    return () => leaving.abort()
  }, [folder, round, tell])

  const imports = known?.of === folder ? known.imports : undefined
  // A document that came after the folder was read.
  const missing = (imports ?? [])
    .filter((one) => one.state === 'completed' && !pages?.some(({ id }) => id === one.document_id))
    .map(({ id }) => id)
    .join()
  const reads = Boolean(pages)
  useEffect(() => {
    if (missing && reads) void again()
  }, [missing, reads, again])

  const lookAgain = () => setRound((before) => before + 1)

  const ask = async (address: string): Promise<'asked' | NotDone> => {
    setCame(undefined)
    const answer = await askImport(folder, address)
    if (typeof answer === 'object') {
      const before = waited.current.of === folder ? waited.current.ids : []
      waited.current = { of: folder, ids: [...before, answer.id] }
    }
    // It may be there although nobody heard the answer.
    if (typeof answer === 'object' || answer === 'lost') lookAgain()
    return typeof answer === 'object' ? 'asked' : answer
  }

  /** True when the server answered. The list is read again: the document may have come just before. */
  const forget = async (id: string) => {
    const done = await forgetImport(folder, id)
    lookAgain()
    return done
  }

  /** From a kept page. What this address failed to give before would lie beside the new answer. */
  const askAgain = async (address: string) => {
    const answer = await ask(address)
    if (answer === 'asked') await Promise.all(failedAt(imports ?? [], address).map(forget))
    return answer
  }

  return { imports, came: came?.of === folder ? came.news : undefined, ask, askAgain, forget }
}
