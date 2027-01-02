import { act } from '@testing-library/react'
import { vi } from 'vitest'

export const voice = (lang: string, more: Partial<SpeechSynthesisVoice> = {}) => ({
  name: lang,
  lang,
  voiceURI: lang,
  localService: true,
  default: false,
  ...more,
})

/** A device that speaks when the test says so. Real voices are tried by hand: this browser has none. */
export function device(...offered: ReturnType<typeof voice>[]) {
  let voices = offered
  let now: SpeechSynthesisUtterance | undefined
  let last: SpeechSynthesisUtterance | undefined
  const said: [string, string | undefined][] = []
  const rates: (number | undefined)[] = []
  const synthesis = Object.assign(new EventTarget(), {
    speaking: false,
    pending: false,
    getVoices: () => voices,
    speak: vi.fn((one: SpeechSynthesisUtterance) => {
      now = one
      last = one
      said.push([one.text, one.voice?.name])
      rates.push(one.rate)
    }),
    cancel: vi.fn(() => {
      const stopped = now
      now = undefined
      // As browsers do: what is stopped says so, and it is not a fault.
      stopped?.onerror?.({ error: 'canceled' } as SpeechSynthesisErrorEvent)
    }),
  })
  vi.stubGlobal('speechSynthesis', synthesis)
  vi.stubGlobal(
    'SpeechSynthesisUtterance',
    class {
      text: string
      constructor(text: string) {
        this.text = text
      }
    },
  )
  const tell = (...names: ('onstart' | 'onend' | 'onerror')[]) => {
    act(() => {
      const one = now
      for (const name of names) {
        if (name !== 'onstart') now = undefined
        one?.[name]?.({ error: 'synthesis-failed' } as SpeechSynthesisErrorEvent)
      }
    })
  }
  return {
    said,
    rates,
    synthesis,
    texts: () => said.map(([text]) => text),
    begins: () => tell('onstart'),
    ends: () => tell('onend'),
    fails: () => tell('onerror'),
    /** Some browsers say that a passage ended after it was stopped. */
    endsLate: () => act(() => last?.onend?.({} as SpeechSynthesisEvent)),
    /** Everything that is left to say. */
    finish: () => {
      while (now) tell('onstart', 'onend')
    },
    arrives: (...more: ReturnType<typeof voice>[]) => {
      voices = more
      act(() => void synthesis.dispatchEvent(new Event('voiceschanged')))
    },
  }
}
