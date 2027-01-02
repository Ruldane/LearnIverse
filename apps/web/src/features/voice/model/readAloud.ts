import { say, type End } from './say'
import type { Speed } from './telling'

/** What is written, in the order of the page. What is put away behind a button is not read. */
const passagesOf = (page: HTMLElement) =>
  [...page.querySelectorAll<HTMLElement>('[data-aloud], [data-aloud-each] > p')]
    .filter((place) => !place.closest('details:not([open])'))
    .map((place) => ({
      place,
      text: place.textContent,
      language: place.closest<HTMLElement>('[lang]')?.lang ?? '',
    }))

/** The page, each passage marked while it is heard. Gives back the way to silence. */
export function readAloud(page: HTMLElement, speed: Speed, tell: (end: End) => void): () => void {
  const passages = passagesOf(page)
  const ended = (end: End) => {
    changes.disconnect()
    tell(end)
  }
  const silence = say(passages, speed, ended, true)
  // Another question, another step or another language: what is heard would no longer be what is written.
  const changes = new MutationObserver(() => {
    if (passages.some(({ place, text }) => !place.isConnected || place.textContent !== text))
      silence()
  })
  changes.observe(page, { childList: true, characterData: true, subtree: true })
  return silence
}
