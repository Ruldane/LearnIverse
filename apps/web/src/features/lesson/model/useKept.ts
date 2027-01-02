import { useCallback, useEffect, useRef, useState } from 'react'

const TIMEOUT_MS = 5_000
const soon = () => AbortSignal.timeout(TIMEOUT_MS)

/**
 * Something that the child chose, and that the server keeps. Undefined while asking. The page obeys at once, and the
 * server keeps the last wish. `read` and `keep` never change.
 */
export function useKept<Wish>(
  read: (signal: AbortSignal) => Promise<Wish>,
  keep: (wish: Wish, limit: () => AbortSignal) => Promise<boolean>,
) {
  const [kept, setKept] = useState<Wish>()
  const [unsure, setUnsure] = useState(false)
  const wish = useRef<Wish>(undefined)
  const busy = useRef(false)

  useEffect(() => {
    const leaving = new AbortController()
    void read(AbortSignal.any([leaving.signal, soon()])).then((found) => {
      if (!leaving.signal.aborted) setKept(found)
    })
    return () => leaving.abort()
  }, [read])

  const choose = useCallback(
    async (next: Wish) => {
      setKept(next)
      wish.current = next
      if (busy.current) return
      busy.current = true
      // One at a time: two requests on their way could arrive in the other order.
      let sent: Wish
      let sure: boolean
      do {
        sent = wish.current
        sure = await keep(sent, soon)
      } while (wish.current !== sent)
      busy.current = false
      setUnsure(!sure)
    },
    [keep],
  )

  return { kept, unsure, choose }
}
