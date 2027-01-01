import { useCallback, useEffect, useRef, useState } from 'react'

import type { Locale } from '../../../shared/i18n/locale'
import { readProblem, submitAnswer, type Problem } from '../api/problem'

const TIMEOUT_MS = 5_000
const soon = () => AbortSignal.timeout(TIMEOUT_MS)

export function useProblem(locale: Locale) {
  /** Undefined while asking, null when it cannot be shown. */
  const [problem, setProblem] = useState<Problem | null>()
  const [failed, setFailed] = useState(false)
  const [sending, setSending] = useState(false)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void readProblem(locale, AbortSignal.any([leaving.signal, soon()])).then((found) => {
      if (!leaving.signal.aborted) setProblem(found)
    })
    return () => leaving.abort()
  }, [locale])

  /** One request at a time. Without a clear answer, the server says where the problem is. */
  const send = useCallback(
    async (request: () => Promise<Problem | null>) => {
      if (busy.current) return
      busy.current = true
      setSending(true)
      setFailed(false)
      const after = await request()
      setProblem(after ?? (await readProblem(locale, soon())))
      setFailed(!after)
      setSending(false)
      busy.current = false
    },
    [locale],
  )

  const answer = (at: Problem, said: number | string) =>
    send(() => submitAnswer(at, said, locale, soon))
  const again = () => send(() => readProblem(locale, soon(), true))

  return { problem, failed, sending, answer, again }
}
