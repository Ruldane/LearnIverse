import { useState, type RefObject } from 'react'

import { Loudspeaker } from '../../../design/bench/Loudspeaker'
import { useI18n } from '../../../shared/i18n/I18n'
import { chooseVoice, useVoices } from '../api/voices'
import type { Speed } from '../model/telling'
import { useAloud } from '../model/useAloud'
import { HowItSounds } from './HowItSounds'

interface Props {
  page: RefObject<HTMLElement | null>
  speed: Speed
  chooseSpeed: (speed: Speed) => unknown
  /** A microphone is open. */
  hushed: boolean
}

/** A voice of this device when it has one, and ours when it has none. */
export function Listen({ page, speed, chooseSpeed, hushed }: Props) {
  const { locale, texts } = useI18n()
  const { voice } = texts
  const voices = useVoices(locale)
  const { state, listen, sample, stop } = useAloud(page, hushed)
  const [open, setOpen] = useState(false)
  const reading = state === 'reading'
  return (
    <section className="listen" aria-label={voice.title}>
      <button type="button" aria-disabled={hushed} onClick={reading ? stop : () => listen(speed)}>
        <Loudspeaker on={reading} />
        {reading ? voice.stop : voice.listen}
      </button>
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {voices.offered.length > 1 ? voice.choose : voice.speed}
      </button>
      {state === 'mute' && <p role="alert">{voice.mute}</p>}
      {open && (
        <HowItSounds
          {...voices}
          speed={speed}
          takeVoice={(next) => {
            chooseVoice(next)
            sample(voice.sample, locale, speed)
          }}
          takeSpeed={(next) => {
            void chooseSpeed(next)
            sample(voice.sample, locale, next)
          }}
        />
      )}
    </section>
  )
}
