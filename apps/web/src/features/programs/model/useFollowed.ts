import { useEffect, useRef, useState } from 'react'

import {
  eraseFollowed,
  readFollowed,
  readGrades,
  writeFollowed,
  type Followed,
  type Grade,
} from '../api/followed'

const TIMEOUT_MS = 5_000
const soon = () => AbortSignal.timeout(TIMEOUT_MS)

interface Known {
  grades: Grade[]
  /** Undefined when nobody answered. */
  written: Followed | undefined
}

/** The program of one child: undefined while asking, null when nothing certain is known. */
export function useFollowed(workspaceId: string, profileId: string) {
  const [known, setKnown] = useState<Known | null>()
  const [problem, setProblem] = useState<'changed' | 'failed'>()
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void Promise.all([readGrades(signal), readFollowed(workspaceId, profileId, signal)]).then(
      ([grades, written]) => {
        if (!leaving.signal.aborted)
          setKnown(grades && written !== null ? { grades, written } : null)
      },
    )
    return () => leaving.abort()
  }, [workspaceId, profileId])

  const show = (written: Followed | null | undefined) =>
    setKnown((before) => (before && written !== null ? { ...before, written } : null))

  const once = async (change: () => Promise<boolean>) => {
    if (busy.current) return false
    busy.current = true
    setProblem(undefined)
    const settled = await change()
    busy.current = false
    return settled
  }

  /** True when the page shows what the server holds, even if somebody else wrote it. */
  const write = (follows: string) =>
    once(async () => {
      const after = known?.written?.version ?? null
      const said = await writeFollowed(workspaceId, profileId, follows, after, soon())
      if (typeof said === 'object') {
        show(said)
        return true
      }
      setProblem(said)
      if (said === 'failed') return false
      show(await readFollowed(workspaceId, profileId, soon()))
      return true
    })

  const erase = () =>
    once(async () => {
      const erased = await eraseFollowed(workspaceId, profileId, soon())
      if (erased) show(undefined)
      else setProblem('failed')
      return erased
    })

  return { known, problem, write, erase, forget: () => setProblem(undefined) }
}
