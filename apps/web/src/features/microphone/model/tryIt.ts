import { openMicrophone, type Refused } from '../api/device'
import { mayTry } from '../api/mine'

/** `closed`: nobody is at fault. `takenBack`: an adult said no. `unsure`: nobody could say that they still say yes. */
export type Trial = 'closed' | 'asking' | 'hearing' | 'heard' | 'takenBack' | 'unsure' | Refused

const MOST_MS = 30_000
const AGAIN_MS = 1_000
/** A voice near the microphone. The noise of a room is under it. */
const A_VOICE = 2

/** Returns how to stop. The microphone closes as soon as it is not certain that an adult still says yes. */
export function tryIt(say: (now: Trial) => void, show: (level: number) => void): () => void {
  const leaving = new AbortController()
  const { signal } = leaving
  const close = (why: Trial) => {
    if (signal.aborted) return
    leaving.abort()
    say(why)
  }
  const stop = () => close('closed')
  const hide = () => document.visibilityState === 'hidden' && stop()
  document.addEventListener('visibilitychange', hide, { signal })
  window.addEventListener('pagehide', stop, { signal })

  /** True while an adult says yes. */
  const still = async () => {
    const answer = await mayTry(signal)
    if (!answer) close(answer === false ? 'takenBack' : 'unsure')
    return !signal.aborted
  }
  const run = async () => {
    say('asking')
    if (!(await still())) return
    let heard = false
    let shown = 0
    const opened = await openMicrophone(signal, {
      level: (now) => {
        // It falls one step at a time: a short word would be gone before an eye sees it.
        shown = Math.max(now, shown - 1)
        show(shown)
        if (heard || now < A_VOICE) return
        heard = true
        say('heard')
      },
      gone: () => close('none'),
    })
    if (opened === 'left') return
    if (opened !== 'open') return close(opened)
    // After another end, it stops nothing: each trial ends once.
    window.setTimeout(stop, MOST_MS)
    // The browser can have waited a long time for its own yes: nothing is said before the adult's.
    if (await still()) say(heard ? 'heard' : 'hearing')
    while (!signal.aborted) {
      await pause()
      if (!signal.aborted) await still()
    }
  }
  void run()
  return stop
}

const pause = () => new Promise<void>((done) => window.setTimeout(done, AGAIN_MS))
