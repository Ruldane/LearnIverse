import { useEffect, useState } from 'react'

import { chooseDoor, readDoor, type Door, type NotDone, type Opens } from '../api/web'

/** How the door of the family stands: undefined while asking, null when nothing certain is known. */
export function useDoor(address: string) {
  const [door, setDoor] = useState<Door | null>()
  const [said, setSaid] = useState<NotDone>()
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const leaving = new AbortController()
    void readDoor(address, leaving.signal).then((found) => {
      if (!leaving.signal.aborted) setDoor(found)
    })
    return () => leaving.abort()
  }, [address])

  /** Something did not go as the page said. The door is read again before the reason is given. */
  const look = async (why: NotDone) => {
    setDoor(await readDoor(address))
    setSaid(why)
  }

  /** The buttons sleep meanwhile, so one wish leaves at a time. */
  const choose = async (opens: Opens) => {
    setBusy(true)
    setSaid(undefined)
    const answer = await chooseDoor(address, opens)
    if (typeof answer === 'object') setDoor(answer)
    else await look(answer)
    setBusy(false)
  }

  return { door, said, busy, choose, look }
}
