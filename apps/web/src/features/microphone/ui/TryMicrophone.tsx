import { useEffect, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { useTrial } from '../model/useTrial'

/** For a child whose adult allowed it. It shows that they are heard, and keeps nothing. */
export function TryMicrophone() {
  const { child: texts } = useI18n().texts.microphone
  const { may, trial, level, start, stop } = useTrial()
  const why = useRef<HTMLParagraphElement>(null)
  useEffect(() => {
    // The button that had the keyboard went away.
    if (trial === 'takenBack' && document.activeElement === document.body) why.current?.focus()
  }, [trial, may])
  const open = trial === 'asking' || trial === 'hearing' || trial === 'heard'
  if (!may && trial === 'closed') return null
  return (
    <section className="microphone" aria-label={texts.title}>
      {may && (
        <button type="button" onClick={open ? stop : start}>
          <Drawing open={open} />
          {open ? texts.stop : texts.try}
        </button>
      )}
      {open && (
        <div className="hearing">
          <span className="level" data-level={trial === 'asking' ? 0 : level} aria-hidden="true">
            {[1, 2, 3, 4, 5].map((step) => (
              <span key={step} className={trial !== 'asking' && level >= step ? 'on' : undefined} />
            ))}
          </span>
          <p role="status">{texts[trial]}</p>
          <p>{texts.stays}</p>
        </div>
      )}
      {!open && trial !== 'closed' && (
        <p role="alert" ref={why} tabIndex={-1}>
          {texts.problems[trial]}
        </p>
      )}
    </section>
  )
}

/** It becomes a square while it is open, like the loudspeaker: what a touch does now. */
function Drawing({ open }: { open: boolean }) {
  return (
    <svg className="loudspeaker" viewBox="0 0 24 24" aria-hidden="true">
      {open ? (
        <rect x="6" y="6" width="12" height="12" rx="1.5" />
      ) : (
        <>
          <rect x="9" y="3" width="6" height="11" rx="3" />
          <path className="wave" d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3" />
        </>
      )}
    </svg>
  )
}
