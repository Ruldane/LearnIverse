export const LOCALES = { en: 'English', fr: 'Français' } as const

export type Locale = keyof typeof LOCALES

export const isLocale = (value: unknown): value is Locale =>
  typeof value === 'string' && Object.hasOwn(LOCALES, value)

/** The address wins, then the languages of the browser, then English. */
export function chooseLocale(search: string, preferred: readonly string[]): Locale {
  const asked = new URLSearchParams(search).get('lang') ?? ''
  const languages = preferred.map((tag) => tag.toLowerCase().split('-')[0] ?? '')
  return [asked, ...languages].find(isLocale) ?? 'en'
}
