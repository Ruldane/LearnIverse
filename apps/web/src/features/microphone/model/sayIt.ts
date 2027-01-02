import type { Locale } from '../../../shared/i18n/locale'
import { understand, type Pieces, type Understood } from '../api/understand'
import { pause, whileAllowed, type Ending } from './whileAllowed'

/** `silent`: there was no sound, so nothing left the page. */
export type Saying =
  Ending | Understood | 'asking' | 'hearing' | 'understanding' | 'silent' | 'trouble'

const MOST_MS = 6_000
/** A finger leaves the button before the last letter is said. */
const LAST_LETTER_MS = 250
/** More than the silence of a room. A small voice is enough. */
const A_SOUND = 1

/** One answer. `done` sends what was said, `leave` throws it away. */
export function sayIt(
  pieces: Pieces,
  language: Locale,
  say: (now: Saying) => void,
  show: (level: number) => void,
) {
  const leaving = new AbortController()
  const { signal } = leaving
  const tell = (now: Saying) => !signal.aborted && say(now)
  let heard = false
  let recorded: (() => Promise<Blob>) | undefined
  let over = false

  tell('asking')
  const close = whileAllowed({
    enough: (allows) => allows === 'answering',
    level: (now, shown) => {
      show(shown)
      heard ||= now >= A_SOUND
    },
    open: (record) => {
      try {
        recorded = record()
      } catch {
        over = true
        close()
        return tell('impossible')
      }
      heard = false
      tell('hearing')
      window.setTimeout(() => void done(), MOST_MS)
    },
    end: (why) => {
      // Closed by `done`, the sound is on its way.
      if (!over) tell(why)
      over = true
    },
  })
  const done = async () => {
    if (over) return
    if (!recorded) return close()
    await pause(LAST_LETTER_MS)
    // Ended meanwhile, by an adult or by the page: the sound is thrown away.
    if (over) return
    over = true
    const sound = await recorded()
    close()
    if (!heard) return tell('silent')
    tell('understanding')
    tell(await understand(sound, pieces, language, signal))
  }
  const leave = () => {
    close()
    leaving.abort()
  }
  return { done: () => void done(), leave }
}
