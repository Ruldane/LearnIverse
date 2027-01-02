import { useSyncExternalStore } from 'react'

/** "fr" for "fr-FR", and for "fr_FR" as some phones write it. */
export const base = (language: string) => language.split(/[-_]/)[0]?.toLowerCase() ?? ''

/** Undefined where the browser cannot speak. */
const synthesis = () =>
  'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window ? speechSynthesis : undefined

/** A voice that stays on this device. Another one would send what is written to a company that nobody here has chosen. */
export function localVoice(language: string): SpeechSynthesisVoice | undefined {
  const near = synthesis()
    ?.getVoices()
    .filter(({ localService, lang }) => localService && base(lang) === base(language))
  return near?.find((voice) => voice.default) ?? near?.[0]
}

function onVoices(tell: () => void) {
  const from = synthesis()
  from?.addEventListener('voiceschanged', tell)
  return () => from?.removeEventListener('voiceschanged', tell)
}

/** The list of a browser often arrives after the page. */
export const useCanSpeak = (language: string) =>
  useSyncExternalStore(onVoices, () => localVoice(language) !== undefined)
