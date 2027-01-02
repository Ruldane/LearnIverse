import { whileAllowed, type Ending } from './whileAllowed'

export type Trial = Ending | 'asking' | 'hearing' | 'heard'

const MOST_MS = 30_000
/** A voice near the microphone. The noise of a room is under it. */
const A_VOICE = 2

/** The sound stays in the page, so each yes of an adult is enough. Returns how to stop. */
export function tryIt(say: (now: Trial) => void, show: (level: number) => void): () => void {
  let heard = false
  say('asking')
  const stop = whileAllowed({
    enough: (allows) => allows !== 'nothing',
    level: (now, shown) => {
      show(shown)
      if (heard || now < A_VOICE) return
      heard = true
      say('heard')
    },
    open: () => {
      say(heard ? 'heard' : 'hearing')
      // After another end, it stops nothing: each trial ends once.
      window.setTimeout(stop, MOST_MS)
    },
    end: say,
  })
  return stop
}
