/**
 * Which voice of this device the child prefers, for each language. It stays in this browser: another device has other
 * voices, and the server has no use for their names.
 */
const keyOf = (language: string) => `learniverse.voice.${language}`
/** For a browser that refuses to keep something. */
const thisVisit = new Map<string, string>()

export function chosenVoice(language: string): string | undefined {
  try {
    return thisVisit.get(language) ?? localStorage.getItem(keyOf(language)) ?? undefined
  } catch {
    return undefined
  }
}

export function keepVoice(language: string, voice: string) {
  try {
    localStorage.setItem(keyOf(language), voice)
  } catch {
    thisVisit.set(language, voice)
  }
}
