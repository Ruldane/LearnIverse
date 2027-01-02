import { useState, type RefObject } from 'react'

import { Loudspeaker } from '../../../design/bench/Loudspeaker'
import { useI18n } from '../../../shared/i18n/I18n'
import { chooseVoice, useVoices } from '../api/voices'
import type { Speed } from '../model/say'
import { useAloud } from '../model/useAloud'
import { HowItSounds } from './HowItSounds'

interface Props {
  page: RefObject<HTMLElement | null>
  speed: Speed
  chooseSpeed: (speed: Speed) => unknown
}

/** Without a voice of this device, there is no button: it would promise what nobody hears. */
export function Listen({ page, speed, chooseSpeed }: Props) {
  const { locale, texts } = useI18n()
  const { voice } = texts
  const voices = useVoices(locale)
  const { state, listen, sample, stop } = useAloud(page)
  const [open, setOpen] = useState(false)
  if (!voices.reads) return null
  const reading = state === 'reading'
  return (
    <section className="listen" aria-label={voice.title}>
      <button type="button" onClick={reading ? stop : () => listen(speed)}>
        <Loudspeaker on={reading} />
        {reading ? voice.stop : voice.listen}
      </button>
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {voices.offered.length > 1 ? voice.choose : voice.speed}
      </button>
      {state === 'mute' && <p role="alert">{voice.mute}</p>}
      {state === 'partly' && <p role="status">{voice.partly}</p>}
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
