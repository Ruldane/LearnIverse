import { useEffect, useRef, useState } from 'react'

/** The lines that somebody is writing and that the server has not kept yet. Leaving them takes two gestures. */
export function useDrafts() {
  const written = useRef(new Set<string>())
  const sending = useRef(new Set<Promise<unknown>>())
  const [warned, setWarned] = useState(false)

  useEffect(() => {
    const asks = (event: BeforeUnloadEvent) => {
      if (written.current.size) event.preventDefault()
    }
    addEventListener('beforeunload', asks)
    return () => removeEventListener('beforeunload', asks)
  }, [])

  const hold = (line: string) => {
    written.current.add(line)
    setWarned(false)
  }
  const drop = (line: string) => written.current.delete(line)

  /** A line on its way: nobody leaves before its answer. */
  const during = async <Answer>(answer: Promise<Answer>) => {
    sending.current.add(answer)
    try {
      return await answer
    } finally {
      sending.current.delete(answer)
    }
  }

  const leave = async (go: () => void) => {
    const now = () => {
      written.current.clear()
      setWarned(false)
      go()
    }
    if (!written.current.size || warned) return now()
    while (sending.current.size) await Promise.all(sending.current)
    if (written.current.size) setWarned(true)
    else now()
  }

  return { warned, hold, drop, during, leave: (go: () => void) => void leave(go) }
}

export type Drafts = ReturnType<typeof useDrafts>
