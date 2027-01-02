import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { nameOf } from '../api/voices'
import type { Speed } from '../model/telling'

const SPEEDS = ['slow', 'usual', 'quick'] as const

interface Props {
  offered: SpeechSynthesisVoice[]
  reads: SpeechSynthesisVoice | undefined
  speed: Speed
  takeVoice: (voice: SpeechSynthesisVoice) => void
  takeSpeed: (speed: Speed) => void
}

/** One gesture to hear and to choose: a name says nothing about a voice. */
export function HowItSounds({ offered, reads, speed, takeVoice, takeSpeed }: Props) {
  const { voice: texts } = useI18n().texts
  const id = useId()
  return (
    <div className="how-it-sounds">
      <p>{texts.try}</p>
      {offered.length > 1 && (
        <div role="group" aria-labelledby={`${id}voice`}>
          <span id={`${id}voice`}>{texts.voice}</span>
          {offered.map((one, at) => (
            <button
              key={one.voiceURI}
              type="button"
              lang={one.lang}
              aria-pressed={one.voiceURI === reads?.voiceURI}
              onClick={() => takeVoice(one)}
            >
              {`${String(at + 1)}. ${nameOf(one)}`}
            </button>
          ))}
        </div>
      )}
      <div role="group" aria-labelledby={`${id}speed`}>
        <span id={`${id}speed`}>{texts.speed}</span>
        {SPEEDS.map((one) => (
          <button
            key={one}
            type="button"
            aria-pressed={one === speed}
            onClick={() => takeSpeed(one)}
          >
            {texts.speeds[one]}
          </button>
        ))}
      </div>
    </div>
  )
}
