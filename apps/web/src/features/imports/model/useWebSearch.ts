import { useEffect, useRef, useState } from 'react'

import type { NotDone } from '../api/web'
import { readQuestions, search, type Found, type Questions } from '../api/webSearch'

/** What can be asked: undefined while asking, null when nothing certain is known. And what came back. */
export function useWebSearch(door: string) {
  const [known, setKnown] = useState<Questions | null>()
  const [found, setFound] = useState<Found | NotDone>()
  const [busy, setBusy] = useState(false)
  const leaves = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void readQuestions(leaving.signal).then((said) => {
      if (!leaving.signal.aborted) setKnown(said)
    })
    return () => leaving.abort()
  }, [])

  /** One at a time: each one counts in the day of the family. */
  const find = async (question: string) => {
    if (leaves.current) return
    leaves.current = true
    setBusy(true)
    setFound(undefined)
    const answer = await search(door, question)
    setFound(answer)
    setBusy(false)
    leaves.current = false
    return answer
  }

  return { known, found, busy, find }
}
