import { useCallback, useEffect, useRef, useState } from 'react'

import { choose, readChoice } from '../api/assistant'

const TIMEOUT_MS = 5_000

type Choice =
  { step: 'checking' } | { step: 'unknown' } | { step: 'known'; profileId: string | null }

const known = (id: string | null | undefined): Choice =>
  id === undefined ? { step: 'unknown' } : { step: 'known', profileId: id }

/** Which child the assistants of this adult can act for. */
export function useAssistant(workspaceId: string) {
  const [choice, setChoice] = useState<Choice>({ step: 'checking' })
  const [failed, setFailed] = useState(false)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    const signal = AbortSignal.any([leaving.signal, AbortSignal.timeout(TIMEOUT_MS)])
    void readChoice(signal).then((id) => {
      if (!leaving.signal.aborted) setChoice(known(id))
    })
    return () => leaving.abort()
  }, [])

  const change = useCallback(
    async (profileId: string | null) => {
      if (busy.current) return
      busy.current = true
      setFailed(false)
      const changed = await choose(workspaceId, profileId, AbortSignal.timeout(TIMEOUT_MS))
      // The change may be made although the answer was lost.
      const now = changed ? profileId : await readChoice(AbortSignal.timeout(TIMEOUT_MS))
      setChoice(known(now))
      setFailed(!changed)
      busy.current = false
    },
    [workspaceId],
  )

  return { choice, failed, change }
}
