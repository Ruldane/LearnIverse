import { useEffect, useRef, useState } from 'react'

import { choose, readChoices, type Allows, type Choice, type NotDone } from '../api/choices'

/** What is allowed for each child: undefined while asking, null when nothing certain is known. */
export function useChoices(workspaceId: string, children: number) {
  const [choices, setChoices] = useState<Map<string, Choice> | null>()
  const [said, setSaid] = useState<NotDone>()
  const [busy, setBusy] = useState(false)
  const sending = useRef(false)

  // A child was added: nobody knows yet what is allowed for them.
  useEffect(() => {
    const leaving = new AbortController()
    void readChoices(workspaceId, leaving.signal).then((found) => {
      if (!leaving.signal.aborted) setChoices(found)
    })
    return () => leaving.abort()
  }, [workspaceId, children])

  /** One wish leaves at a time. After a strange answer, what is true is read again before the reason is given. */
  const change = async (child: string, allows: Allows) => {
    if (sending.current) return
    sending.current = true
    setBusy(true)
    setSaid(undefined)
    const answer = await choose(workspaceId, child, allows)
    if (typeof answer === 'object') setChoices((before) => new Map(before).set(child, answer))
    else {
      setChoices(await readChoices(workspaceId, new AbortController().signal))
      setSaid(answer)
    }
    setBusy(false)
    sending.current = false
  }
  return { choices, said, busy, change }
}
