import { useEffect, useRef, useState, type RefObject } from 'react'

import { readAloud, type End } from './readAloud'

/** Reads a page when it is asked, and never by itself. Silence when the child leaves. */
export function useAloud(page: RefObject<HTMLElement | null>) {
  const [state, setState] = useState<End | 'reading'>('quiet')
  const silence = useRef<() => void>(undefined)
  const stop = () => silence.current?.()

  const listen = () => {
    if (!page.current) return
    setState('reading')
    silence.current = readAloud(page.current, setState)
  }

  useEffect(() => {
    // A browser goes on speaking after its page is gone.
    window.addEventListener('pagehide', stop)
    return () => {
      window.removeEventListener('pagehide', stop)
      stop()
    }
  }, [])

  return { state, listen, stop }
}
