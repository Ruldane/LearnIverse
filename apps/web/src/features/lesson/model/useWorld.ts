import { useCallback, useEffect, useRef, useState } from 'react'

import { chooseWorld, readWorld } from '../api/world'
import type { World } from '../../../shared/world'

const TIMEOUT_MS = 5_000
const soon = () => AbortSignal.timeout(TIMEOUT_MS)

/** Where the child works. Undefined while asking. The page obeys at once, and the server keeps the last wish. */
export function useWorld() {
  const [world, setWorld] = useState<World>()
  const [moved, setMoved] = useState(false)
  const [unsure, setUnsure] = useState(false)
  const wish = useRef<World>(undefined)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void readWorld(AbortSignal.any([leaving.signal, soon()])).then((kept) => {
      if (!leaving.signal.aborted) setWorld(kept)
    })
    return () => leaving.abort()
  }, [])

  const choose = useCallback(async (next: World) => {
    setWorld(next)
    setMoved(true)
    wish.current = next
    if (busy.current) return
    busy.current = true
    // One at a time: two requests on their way could arrive in the other order.
    let sent: World
    let kept: boolean
    do {
      sent = wish.current
      kept = await chooseWorld(sent, soon)
    } while (wish.current !== sent)
    busy.current = false
    setUnsure(!kept)
  }, [])

  return { world, moved, unsure, choose }
}
