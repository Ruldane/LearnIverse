import en from '../../../locales/en/voice.json'
import fr from '../../../locales/fr/voice.json'
import { base } from '../api/voices'

/** By the language of the words, which is not always the one of the page. */
const FRACTIONS = new Map([
  ['en', en.fractions],
  ['fr', fr.fractions],
])
// Not inside a date.
const FRACTION = /(?<![\d/])(\d+)\/(\d+)(?![\d/])/g

/** What a voice has to say for what is written. Left alone, it reads 1/3 as a date, or as "one slash three". */
export function spoken(text: string, language: string): string {
  const words = FRACTIONS.get(base(language))
  if (!words) return text
  return text.replace(FRACTION, (written, n: string, d: string) => {
    if (Number(d) < 2) return written
    const name = (n === '1' ? words.part : words.parts)[Number(d) - 2]
    if (!name) return words.over.replace('{n}', n).replace('{d}', d)
    return `${n === '1' ? words.one : n} ${name}`
  })
}
