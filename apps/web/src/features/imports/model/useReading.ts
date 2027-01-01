import { useEffect, useState } from 'react'

import {
  askReading,
  correctLine,
  readReading,
  type Correction,
  type Reading,
} from '../api/readings'

const FIRST_WAIT_MS = 1_000
const LONGEST_WAIT_MS = 5_000

/** What became of a correction. `changed` means that somebody else was there before. */
export type Outcome = 'kept' | 'changed' | 'closed' | 'lost'

/**
 * The text of one kept page: undefined while asking, null when nothing certain is known. It is asked for when nobody
 * did, and followed until it is over.
 */
export function useReading(folder: string, documentId: string) {
  const [reading, setReading] = useState<Reading | null>()
  const [round, setRound] = useState({ number: 0, anew: false })

  useEffect(() => {
    const leaving = new AbortController()
    void follow(folder, documentId, round.anew, leaving.signal, setReading)
    return () => leaving.abort()
  }, [folder, documentId, round])

  /** After a failure, a new reading is asked for. Otherwise the last one is only read again. */
  const again = () => {
    setRound({ number: round.number + 1, anew: reading?.state === 'failed' })
    setReading(undefined)
  }

  const correct = async (
    page: number,
    line: number,
    text: string | null,
    after: string | null,
  ): Promise<Outcome> => {
    if (!reading) return 'closed'
    const answer = await correctLine(folder, documentId, reading.id, { page, line, text, after })
    if (typeof answer === 'object') {
      setReading((now) => now && { ...now, corrections: placed(now.corrections, answer) })
      return 'kept'
    }
    if (answer !== 'changed') return answer
    const now = await readReading(folder, documentId)
    if (!now || now === 'none') return 'lost'
    setReading(now)
    return 'changed'
  }

  return { reading, again, correct }
}

async function follow(
  folder: string,
  documentId: string,
  anew: boolean,
  leaving: AbortSignal,
  tell: (reading: Reading | null) => void,
) {
  let found = anew ? 'none' : await readReading(folder, documentId, leaving)
  if (found === 'none' && !leaving.aborted) found = await askReading(folder, documentId, leaving)
  let wait = FIRST_WAIT_MS
  while (!leaving.aborted) {
    if (found === 'none') found = null
    tell(found as Reading | null)
    if (found?.state !== 'queued' && found?.state !== 'running') return
    await new Promise((resolve) => setTimeout(resolve, wait))
    wait = Math.min(LONGEST_WAIT_MS, wait * 1.5)
    if (!leaving.aborted) found = await readReading(folder, documentId, leaving)
  }
}

const placed = (before: Correction[], one: Correction) => [
  ...before.filter(({ page, line }) => page !== one.page || line !== one.line),
  one,
]
