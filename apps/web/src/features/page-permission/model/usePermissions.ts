import { useEffect, useRef, useState } from 'react'

import {
  agree,
  readPermissions,
  takeBack,
  type PageSeen,
  type Permissions,
  type Refusal,
} from '../api/permissions'

/** The pages of one child that may leave: undefined while asking, null when nothing certain is known. */
export function usePermissions(address: string) {
  const [known, setKnown] = useState<Permissions | null>()
  const [said, setSaid] = useState<Refusal | 'takenBack'>()
  const [gestures, setGestures] = useState(0)
  const [round, setRound] = useState(0)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void readPermissions(address, leaving.signal).then((found) => {
      if (!leaving.signal.aborted) setKnown(found)
    })
    return () => leaving.abort()
  }, [address, round])

  /** One request at a time. `gestures` counts those that are over, for the keyboard. */
  const once = async (
    gesture: () => Promise<Permissions | Refusal>,
    then: 'takenBack' | undefined,
  ) => {
    if (busy.current) return
    busy.current = true
    setSaid(undefined)
    const answer = await gesture()
    if (typeof answer === 'object') setKnown(answer)
    setSaid(typeof answer === 'object' ? then : answer)
    setGestures((before) => before + 1)
    busy.current = false
  }

  return {
    known,
    said,
    gestures,
    agree: (seen: PageSeen, recipient: string) =>
      void once(() => agree(address, seen, recipient), undefined),
    takeBack: (id: string) => void once(() => takeBack(address, id), 'takenBack'),
    lookAgain: () => {
      setKnown(undefined)
      setRound((before) => before + 1)
    },
  }
}
