import { localVoice } from '../api/voices'
import { spoken } from './spoken'

export type Speed = 'slow' | 'usual' | 'quick'

/** How it ended. "mute": this device offers a voice, and says nothing. "partly": a passage has no voice here. */
export type End = 'quiet' | 'partly' | 'mute'

export interface Passage {
  text: string
  language: string
  /** Where it is written. It is marked while it is heard. */
  place?: HTMLElement
}

// Measured with three voices of Windows. Slow lasts 24 % longer in Chrome and 39 % in Edge, quick 10 % and 20 % less.
// Chrome does nothing at all with 1.25.
const RATE: Record<Speed, number> = { slow: 0.6, usual: 1, quick: 1.5 }

// A voice of a device starts in less than half a second. One that never starts would leave the child waiting.
const TO_START_MS = 5_000

/** One passage after the other. Gives back the way to silence. */
export function say(passages: Passage[], speed: Speed, tell: (end: End) => void): () => void {
  const left = passages.filter(({ language }) => localVoice(language))
  const atTheEnd = left.length < passages.length ? 'partly' : 'quiet'
  let over = false
  let waiting = 0

  function finish(end: End) {
    if (over) return
    over = true
    clearTimeout(waiting)
    passages.forEach(({ place }) => delete place?.dataset.saying)
    speechSynthesis.cancel()
    tell(end)
  }

  function next() {
    const passage = left.shift()
    if (!passage) return finish(atTheEnd)
    const { place, text, language } = passage
    const words = new SpeechSynthesisUtterance(spoken(text, language))
    const voice = localVoice(language)
    // Without this, the browser takes the voice that it prefers, and it can be a remote one.
    if (!voice) return finish('mute')
    words.voice = voice
    words.lang = voice.lang
    words.rate = RATE[speed]
    let started = false
    words.onstart = () => {
      started = true
      clearTimeout(waiting)
      if (place && !over) place.dataset.saying = ''
    }
    words.onend = () => {
      delete place?.dataset.saying
      if (over) return
      // Some browsers list voices and end each sentence at once, without a sound.
      if (started) next()
      else finish('mute')
    }
    words.onerror = () => finish('mute')
    waiting = window.setTimeout(() => finish('mute'), TO_START_MS)
    speechSynthesis.speak(words)
  }

  next()
  return () => finish('quiet')
}
