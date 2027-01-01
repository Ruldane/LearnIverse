import { useEffect, useRef, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import { askDraft, decideDraft, readDraft, type Decision, type Draft } from '../api/drafts'

const FIRST_WAIT_MS = 1_000
const LONGEST_WAIT_MS = 5_000

/**
 * The last lesson asked for one child: undefined while asking, 'none' before the first, null when nothing certain is
 * known. It is followed until it is written.
 */
export function useDraft(address: string) {
  const [draft, setDraft] = useState<Draft | 'none' | null>()
  const [problem, setProblem] = useState<'changed' | 'failed'>()
  const [gestures, setGestures] = useState(0)
  const [round, setRound] = useState(0)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void follow(address, leaving.signal, setDraft)
    return () => leaving.abort()
  }, [address, round])

  /** One request at a time. `gestures` counts those that are over, for the keyboard. */
  const once = async (gesture: () => Promise<void>) => {
    if (busy.current) return
    busy.current = true
    setProblem(undefined)
    await gesture()
    setGestures((before) => before + 1)
    busy.current = false
  }

  const ask = (language: Locale) =>
    once(async () => {
      const asked = await askDraft(address, language)
      if (!asked) return setProblem('failed')
      setDraft(asked)
      setRound((before) => before + 1)
    })

  const decide = (id: string, decision: Decision) =>
    once(async () => {
      const said = await decideDraft(address, id, decision)
      if (said === 'changed') setDraft(await readDraft(address))
      else if (said) return setDraft(said)
      setProblem(said ?? 'failed')
    })

  const lookAgain = () => {
    setDraft(undefined)
    setRound((before) => before + 1)
  }

  return { draft, problem, gestures, ask, decide, lookAgain }
}

async function follow(
  address: string,
  leaving: AbortSignal,
  tell: (draft: Draft | 'none' | null) => void,
) {
  for (let wait = FIRST_WAIT_MS; ; wait = Math.min(LONGEST_WAIT_MS, wait * 1.5)) {
    const found = await readDraft(address, leaving)
    if (leaving.aborted) return
    tell(found)
    if (!found || found === 'none') return
    if (found.state !== 'queued' && found.state !== 'running') return
    await new Promise((resolve) => setTimeout(resolve, wait))
    if (leaving.aborted) return
  }
}
