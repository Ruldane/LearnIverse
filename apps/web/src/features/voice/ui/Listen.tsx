import type { RefObject } from 'react'

import { Loudspeaker } from '../../../design/bench/Loudspeaker'
import { useI18n } from '../../../shared/i18n/I18n'
import { useCanSpeak } from '../api/voices'
import { useAloud } from '../model/useAloud'

/** Without a voice of this device, there is no button: it would promise what nobody hears. */
export function Listen({ page }: { page: RefObject<HTMLElement | null> }) {
  const { locale, texts } = useI18n()
  const { voice } = texts
  const canSpeak = useCanSpeak(locale)
  const { state, listen, stop } = useAloud(page)
  if (!canSpeak) return null
  const reading = state === 'reading'
  return (
    <section className="listen" aria-label={voice.title}>
      <button type="button" onClick={reading ? stop : listen}>
        <Loudspeaker on={reading} />
        {reading ? voice.stop : voice.listen}
      </button>
      {state === 'mute' && <p role="alert">{voice.mute}</p>}
      {state === 'partly' && <p role="status">{voice.partly}</p>}
    </section>
  )
}
