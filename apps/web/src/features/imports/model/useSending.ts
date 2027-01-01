import { useEffect, useRef, useState } from 'react'

import { sendPage, type Kind, type Refusal } from '../api/documents'
import type { useFolder } from './useFolder'

/** What the page said last. `preparing` and `sending` last, the others are over. */
export type Said = 'preparing' | 'sending' | 'kept' | 'already' | 'stopped' | 'not_drawn' | Refusal

/** The page as it leaves. Null when this browser cannot make it. */
export type Make = () => Promise<{ content: Blob; kind: Kind } | null>

/** One page at a time, to the folder that was chosen when the button was pressed. */
export function useSending(folder: string, { pages, again, change }: ReturnType<typeof useFolder>) {
  const [said, setSaid] = useState<Said>()
  const stopper = useRef<AbortController>(null)
  useEffect(() => () => stopper.current?.abort(), [])

  /** True when the server said that the page is kept. */
  const send = async (make: Make) => {
    const stop = new AbortController()
    stopper.current = stop
    setSaid('preparing')
    const page = await make()
    if (!page || stop.signal.aborted) {
      setSaid(page ? 'stopped' : 'not_drawn')
      return false
    }
    setSaid('sending')
    const answer = await sendPage(folder, page, stop.signal)
    if (typeof answer === 'object') {
      setSaid(pages?.some(({ id }) => id === answer.id) ? 'already' : 'kept')
      change((before) => [answer, ...before.filter(({ id }) => id !== answer.id)])
      return true
    }
    setSaid(stop.signal.aborted ? 'stopped' : answer)
    // It may be there although nobody heard the answer.
    if (answer === 'lost') await again()
    return false
  }

  const busy = said === 'preparing' || said === 'sending'
  return { busy, said, say: setSaid, send, stop: () => stopper.current?.abort() }
}
