import { useEffect, useRef, useState, type RefObject } from 'react'

import { readAloud } from './readAloud'
import { say, type End } from './say'
import type { Speed } from './telling'

/** `hushed`: a microphone is open, and would hear it. Reads a page, or one sentence to try a voice, when it is asked and never by itself. Silence when the child leaves. */
export function useAloud(page: RefObject<HTMLElement | null>, hushed: boolean) {
  const [state, setState] = useState<End | 'reading' | 'trying'>('quiet')
  const silence = useRef<() => void>(undefined)
  const stop = () => silence.current?.()

  // One thing is heard at a time.
  const listen = (speed: Speed) => {
    stop()
    if (!page.current || hushed) return
    setState('reading')
    silence.current = readAloud(page.current, speed, setState)
  }
  const sample = (text: string, language: string, speed: Speed) => {
    stop()
    if (hushed) return
    setState('trying')
    // Another voice in its place would say that this one works.
    silence.current = say([{ text, language }], speed, setState, false)
  }

  useEffect(() => {
    if (hushed) silence.current?.()
  }, [hushed])

  useEffect(() => {
    // A browser goes on speaking after its page is gone.
    window.addEventListener('pagehide', stop)
    return () => {
      window.removeEventListener('pagehide', stop)
      stop()
    }
  }, [])

  return { state, listen, sample, stop }
}
