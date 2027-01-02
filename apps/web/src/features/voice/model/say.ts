import { askOurs } from '../api/ours'
import { localVoice } from '../api/voices'
import { spoken } from './spoken'
import type { Speed } from './telling'
import { withOurs } from './withOurs'
import { withTheDevice } from './withTheDevice'

/** How it ended. "mute": no voice could say it. */
export type End = 'quiet' | 'mute'

export interface Passage {
  text: string
  language: string
  /** Where it is written. It is marked while it is heard. */
  place?: HTMLElement
}

// A voice of a device starts in less than half a second. One that never starts would leave the child waiting.
const DEVICE_MS = 5_000
// Ours needs half a second, and nine on a small computer that is busy. The server gives up after thirteen.
const OURS_MS = 15_000

/**
 * One passage after the other: with a voice of this device, or else with ours. Gives back the way to silence.
 * `orOurs`: ours also takes the place of a voice of the device that says nothing.
 */
export function say(
  passages: Passage[],
  speed: Speed,
  tell: (end: End) => void,
  orOurs: boolean,
): () => void {
  const asked = new AbortController()
  const sounds = new Map<Passage, Promise<Blob | null>>()
  let at = 0
  let deviceWorks = true
  // What a voice tells after its turn is not listened to.
  let turn = 0
  let waiting = 0
  let quiet: () => void = () => undefined

  const voiceFor = ({ language }: Passage) => (deviceWorks ? localVoice(language) : undefined)

  function soundOf(passage: Passage) {
    const { text, language } = passage
    const sound = sounds.get(passage) ?? askOurs(spoken(text, language), language, asked.signal)
    sounds.set(passage, sound)
    return sound
  }

  function silence() {
    turn += 1
    clearTimeout(waiting)
    passages.forEach(({ place }) => delete place?.dataset.saying)
    quiet()
    quiet = () => undefined
  }

  function finish(end: End) {
    silence()
    asked.abort()
    tell(end)
  }

  function next() {
    const passage = passages[at]
    if (!passage) return finish('quiet')
    const mine = ++turn
    const inTurn = (then: () => void) => () => {
      if (mine === turn) then()
    }
    const voice = voiceFor(passage)
    const telling = {
      starts: inTurn(() => {
        clearTimeout(waiting)
        if (passage.place) passage.place.dataset.saying = ''
        const after = passages[at + 1]
        // Made while this one is heard, so that nobody waits between the two.
        if (after && !voiceFor(after)) void soundOf(after)
      }),
      ends: inTurn(() => {
        delete passage.place?.dataset.saying
        quiet = () => undefined
        at += 1
        next()
      }),
      fails: inTurn(() => {
        if (!voice || !orOurs) return finish('mute')
        silence()
        deviceWorks = false
        next()
      }),
    }
    waiting = window.setTimeout(telling.fails, voice ? DEVICE_MS : OURS_MS)
    quiet = voice
      ? withTheDevice(spoken(passage.text, passage.language), voice, speed, telling)
      : withOurs(soundOf(passage), speed, telling)
  }

  next()
  return () => finish('quiet')
}
