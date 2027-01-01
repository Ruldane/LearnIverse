import type { Locale } from '../../../shared/i18n/locale'

/**
 * Each number was read on 2027-01-01 on the page of its service or of its government, see docs/design/talk.md.
 * `say` is the key of its sentence. The first one of a country is for a danger right now.
 */
export const NUMBERS = {
  FR: [
    { number: '112', say: 'now' },
    { number: '114', say: 'silent', sms: true },
    { number: '119', say: 'fr119' },
    { number: '3114', say: 'fr3114' },
  ],
  GB: [
    { number: '999', say: 'now' },
    { number: '0800 1111', say: 'childline' },
  ],
  CA: [
    { number: '911', say: 'now' },
    { number: '1-800-668-6868', say: 'kidsHelpPhone' },
    { number: '686868', say: 'kidsHelpText', sms: true },
    { number: '988', say: 'ca988' },
  ],
  US: [
    { number: '911', say: 'now' },
    { number: '1-800-422-4453', say: 'childhelp' },
    { number: '988', say: 'us988' },
  ],
} as const

export type Country = keyof typeof NUMBERS
export type HelpNumber = (typeof NUMBERS)[Country][number]

const isCountry = (name: string | undefined): name is Country =>
  name !== undefined && name in NUMBERS

/**
 * The country that the browser says. A guess: the page always offers the others. Many browsers in France say
 * American English, so a page in French believes a French-speaking one only.
 */
export function countryOf(languages: readonly string[], locale: Locale): Country {
  const heard = locale === 'fr' ? languages.filter((one) => one.startsWith('fr')) : languages
  const said = heard.map((one) => one.split('-').at(-1)).find(isCountry)
  return said ?? (locale === 'fr' ? 'FR' : 'GB')
}

export const addressOf = (one: HelpNumber) =>
  `${'sms' in one ? 'sms' : 'tel'}:${one.number.replace(/[ -]/g, '')}`
