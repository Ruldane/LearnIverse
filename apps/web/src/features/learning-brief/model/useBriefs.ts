import { useCallback, useEffect, useRef, useState } from 'react'

import {
  eraseBrief,
  readBriefs,
  writeBrief,
  type Briefs,
  type Said,
  type Subject,
} from '../api/briefs'

const TIMEOUT_MS = 5_000
const soon = () => AbortSignal.timeout(TIMEOUT_MS)

/** What is written about one child: undefined while asking, null when nothing certain is known. */
export function useBriefs(workspaceId: string, profileId: string) {
  const [briefs, setBriefs] = useState<Briefs | null>()
  const [problem, setProblem] = useState<'changed' | 'failed'>()
  const busy = useRef(false)
  const [writing, setWriting] = useState(false)

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readBriefs(workspaceId, profileId, signal).then((found) => {
      if (!leaving.signal.aborted) setBriefs(found)
    })
    return () => leaving.abort()
  }, [workspaceId, profileId])

  const once = useCallback(async (change: () => Promise<boolean>) => {
    if (busy.current) return false
    busy.current = true
    setWriting(true)
    setProblem(undefined)
    const settled = await change()
    busy.current = false
    setWriting(false)
    return settled
  }, [])

  /** True when the page shows what the server holds, even if somebody else wrote it. */
  const write = (subject: Subject, answers: Said) =>
    once(async () => {
      const after = briefs?.[subject]?.version ?? null
      const said = await writeBrief(workspaceId, profileId, subject, answers, after, soon())
      if (typeof said === 'object') {
        setBriefs((before) => ({ ...before, [subject]: said }))
        return true
      }
      setProblem(said)
      if (said === 'failed') return false
      setBriefs(await readBriefs(workspaceId, profileId, soon()))
      return true
    })

  const erase = (subject: Subject) =>
    once(async () => {
      if (await eraseBrief(workspaceId, profileId, subject, soon())) {
        setBriefs((before) => ({ ...before, [subject]: undefined }))
        return true
      }
      setProblem('failed')
      return false
    })

  return { briefs, problem, writing, write, erase, forget: () => setProblem(undefined) }
}
