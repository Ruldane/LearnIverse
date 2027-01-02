import { useCallback, useEffect, useRef, useState } from 'react'

import type { Allows } from '../api/choices'
import { allowedNow } from '../api/mine'

/** The microphone of a page: what an adult allows, and the one thing that has it open. */
export function useMicrophone() {
  // Null until it is certain.
  const [allows, setAllows] = useState<Allows | null>(null)
  const [open, setOpen] = useState(false)
  const [asked, setAsked] = useState(0)
  const stopping = useRef<() => void>(undefined)

  useEffect(() => {
    const leaving = new AbortController()
    void allowedNow(leaving.signal).then((now) => {
      if (!leaving.signal.aborted) setAllows(now)
    })
    return () => leaving.abort()
  }, [asked])

  /** Two things never have it at the same time: who had it ends first. */
  const take = useCallback((begin: () => () => void) => {
    stopping.current?.()
    setOpen(true)
    stopping.current = begin()
  }, [])
  const closed = useCallback((takenBack: boolean) => {
    setOpen(false)
    if (!takenBack) return
    setAllows(null)
    // Something else can still be allowed.
    setAsked((times) => times + 1)
  }, [])
  return { allows, open, take, closed }
}

export type Microphone = ReturnType<typeof useMicrophone>
