import { useEffect, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Microphone } from '../model/useMicrophone'
import { useTrial } from '../model/useTrial'
import { Drawing, Level } from './Level'

/** For a child whose adult allowed it. It shows that they are heard, and keeps nothing. */
export function TryMicrophone({ microphone }: { microphone: Microphone }) {
  const { child: texts } = useI18n().texts.microphone
  const { may, open, trial, level, start, stop } = useTrial(microphone)
  const why = useRef<HTMLParagraphElement>(null)
  useEffect(() => {
    // The button that had the keyboard went away.
    if (trial === 'takenBack' && document.activeElement === document.body) why.current?.focus()
  }, [trial, may])
  if (!may && trial === 'closed') return null
  return (
    <section className="microphone" aria-label={texts.title}>
      {may && (
        <button type="button" onClick={open ? stop : start}>
          <Drawing open={open} />
          {open ? texts.stop : texts.try}
        </button>
      )}
      {(trial === 'asking' || trial === 'hearing' || trial === 'heard') && (
        <div className="hearing">
          <Level level={trial === 'asking' ? 0 : level} />
          <p role="status">{texts[trial]}</p>
          <p>{texts.stays}</p>
        </div>
      )}
      {!open &&
        trial !== 'closed' &&
        trial !== 'asking' &&
        trial !== 'hearing' &&
        trial !== 'heard' && (
          <p role="alert" ref={why} tabIndex={-1}>
            {texts.problems[trial]}
          </p>
        )}
    </section>
  )
}
