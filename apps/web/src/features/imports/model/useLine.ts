import { useState } from 'react'

import type { Correction, Line } from '../api/readings'
import type { Drafts } from './useDrafts'
import type { Outcome } from './useReading'

/**
 * One line: what was read, what was kept after it, and what somebody is writing. While two people disagree, what is
 * written leaves only when this person says so.
 */
export function useLine(props: {
  name: string
  line: Line
  correction: Correction | undefined
  correct: (text: string | null, after: string | null) => Promise<Outcome>
  drafts: Drafts
}) {
  const { name, line, correction, correct, drafts } = props
  const [draft, setDraft] = useState<string>()
  const [said, setSaid] = useState<Outcome | 'sending'>()
  const now = (correction ? correction.text : line.text) ?? ''

  const forget = () => {
    drafts.drop(name)
    setDraft(undefined)
  }
  const write = (words: string) => {
    drafts.hold(name)
    setDraft(words)
    if (said !== 'changed') setSaid(undefined)
  }
  const send = async (words: string) => {
    if (said === 'sending') return
    setSaid('sending')
    const text = words.trim() || null
    const outcome = await drafts.during(
      correct(text, correction?.version ?? null).then((answer) => {
        if (answer === 'kept') forget()
        return answer
      }),
    )
    setSaid(outcome)
  }

  return {
    said,
    words: draft ?? now,
    /** Nothing is being written, and the line is empty. */
    out: draft === undefined && !now,
    corrected: now !== line.text,
    write,
    /** When the person goes away from the line. */
    left: () => {
      if (draft === undefined || said === 'changed') return
      if (draft.trim() === now) forget()
      else void send(draft)
    },
    mine: () => void send(draft ?? now),
    theirs: () => {
      forget()
      setSaid(undefined)
    },
    putBack: () => {
      if (said === 'sending') return
      write(line.text)
      void send(line.text)
    },
  }
}
