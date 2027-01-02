import { useSyncExternalStore } from 'react'

import { chosenVoice, keepVoice } from './chosen'

// A phone can have forty. A child who has heard six has chosen.
const ENOUGH = 6

/** "fr" for "fr-FR", and for "fr_FR" as some phones write it. */
export const base = (language: string) => language.split(/[-_]/)[0]?.toLowerCase() ?? ''

/** Undefined where the browser cannot speak. */
const synthesis = () =>
  'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window ? speechSynthesis : undefined

/**
 * The voices that stay on this device, the preferred one first. Another one would send what is written to a company
 * that nobody here has chosen.
 */
function localVoices(language: string): SpeechSynthesisVoice[] {
  const near = (synthesis()?.getVoices() ?? []).filter(
    ({ localService, lang }) => localService && base(lang) === base(language),
  )
  return [...near.filter((voice) => voice.default), ...near.filter((voice) => !voice.default)]
}

/** The one that the child chose, when it is still a voice of this device. */
export function localVoice(language: string): SpeechSynthesisVoice | undefined {
  const near = localVoices(language)
  const chosen = chosenVoice(base(language))
  return near.find(({ voiceURI }) => voiceURI === chosen) ?? near[0]
}

export const chooseVoice = (voice: SpeechSynthesisVoice) =>
  keepVoice(base(voice.lang), voice.voiceURI)

/** "Hortense" for "Microsoft Hortense - French (France)". */
export const nameOf = ({ name }: SpeechSynthesisVoice) =>
  name.replace(/^Microsoft /, '').replace(/ - .*$/, '')

function onVoices(tell: () => void) {
  const from = synthesis()
  from?.addEventListener('voiceschanged', tell)
  return () => from?.removeEventListener('voiceschanged', tell)
}

/**
 * What can be chosen, and what reads. The list of a browser often arrives after the page. A choice says a sentence, and
 * that draws the page again.
 */
export function useVoices(language: string) {
  const now = () =>
    [localVoice(language), ...localVoices(language)].map((voice) => voice?.voiceURI).join('\n')
  useSyncExternalStore(onVoices, now)
  return { offered: localVoices(language).slice(0, ENOUGH), reads: localVoice(language) }
}
