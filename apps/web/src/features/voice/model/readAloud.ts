import { localVoice } from '../api/voices'
import { spoken } from './spoken'

/** How it ended. "mute": this device offers a voice, and says nothing. "partly": a passage has no voice here. */
export type End = 'quiet' | 'partly' | 'mute'

// A voice of a device starts in less than half a second. One that never starts would leave the child waiting.
const TO_START_MS = 5_000

interface Passage {
  place: HTMLElement
  text: string
  language: string
}

/** What is written, in the order of the page. What is put away behind a button is not read. */
const passagesOf = (page: HTMLElement): Passage[] =>
  [...page.querySelectorAll<HTMLElement>('[data-aloud], [data-aloud-each] > p')]
    .filter((place) => !place.closest('details:not([open])'))
    .map((place) => ({
      place,
      text: place.textContent,
      language: place.closest<HTMLElement>('[lang]')?.lang ?? '',
    }))

/** One passage after the other, each one marked while it is heard. Gives back the way to silence. */
export function readAloud(page: HTMLElement, tell: (end: End) => void): () => void {
  const passages = passagesOf(page)
  const left = passages.filter(({ language }) => localVoice(language))
  const atTheEnd = left.length < passages.length ? 'partly' : 'quiet'
  let over = false
  let waiting = 0

  function finish(end: End) {
    if (over) return
    over = true
    clearTimeout(waiting)
    changes.disconnect()
    passages.forEach(({ place }) => delete place.dataset.saying)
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
    let started = false
    words.onstart = () => {
      started = true
      clearTimeout(waiting)
      if (!over) place.dataset.saying = ''
    }
    words.onend = () => {
      delete place.dataset.saying
      if (over) return
      // Some browsers list voices and end each sentence at once, without a sound.
      if (started) next()
      else finish('mute')
    }
    words.onerror = () => finish('mute')
    waiting = window.setTimeout(() => finish('mute'), TO_START_MS)
    speechSynthesis.speak(words)
  }

  // Another question, another step or another language: what is heard would no longer be what is written.
  const changes = new MutationObserver(() => {
    if (passages.some(({ place, text }) => !place.isConnected || place.textContent !== text))
      finish('quiet')
  })
  changes.observe(page, { childList: true, characterData: true, subtree: true })
  next()
  return () => finish('quiet')
}
