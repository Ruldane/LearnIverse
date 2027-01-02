import { openMicrophone, type Refused, type StartRecording } from '../api/device'
import type { Allows } from '../api/choices'
import { allowedNow } from '../api/mine'

/** `closed`: nobody is at fault. `takenBack`: an adult said no. `unsure`: nobody could say that they still say yes. */
export type Ending = 'closed' | 'takenBack' | 'unsure' | Refused

const AGAIN_MS = 1_000

interface Wish {
  enough: (allows: Allows) => boolean
  /** It is open, and an adult still says yes. */
  open: (record: StartRecording) => void
  /** What the microphone hears now, and what an eye can follow. */
  level: (now: number, shown: number) => void
  /** Once, and the microphone is closed before. */
  end: (why: Ending) => void
}

/** Open the microphone, and close it as soon as it is not certain that an adult still says yes. Returns how to stop. */
export function whileAllowed({ enough, open, level, end }: Wish): () => void {
  const leaving = new AbortController()
  const { signal } = leaving
  const close = (why: Ending) => {
    if (signal.aborted) return
    leaving.abort()
    end(why)
  }
  const stop = () => close('closed')
  const hide = () => document.visibilityState === 'hidden' && stop()
  document.addEventListener('visibilitychange', hide, { signal })
  window.addEventListener('pagehide', stop, { signal })

  /** True while an adult says yes. */
  const still = async () => {
    const allows = await allowedNow(signal)
    if (!allows || !enough(allows)) close(allows ? 'takenBack' : 'unsure')
    return !signal.aborted
  }
  const run = async () => {
    if (!(await still())) return
    let shown = 0
    const opened = await openMicrophone(signal, {
      level: (now) => {
        // It falls one step at a time: a short word would be gone before an eye sees it.
        shown = Math.max(now, shown - 1)
        level(now, shown)
      },
      gone: () => close('none'),
    })
    if (opened === 'left') return
    if (typeof opened !== 'function') return close(opened)
    // The browser can have waited a long time for its own yes: nothing is done before the adult's.
    if (await still()) open(opened)
    while (!signal.aborted) {
      await pause(AGAIN_MS)
      if (!signal.aborted) await still()
    }
  }
  void run()
  return stop
}

export const pause = (time: number) => new Promise<void>((done) => window.setTimeout(done, time))
