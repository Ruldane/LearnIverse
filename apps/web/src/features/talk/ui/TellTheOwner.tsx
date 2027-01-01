import { useLayoutEffect, useRef, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { raiseAlert, type Reason } from '../api/alert'

const REASONS: readonly Reason[] = ['hurt', 'very_bad', 'something_else']

/** Three sentences, and one touch. Nothing is written, and nothing is asked again. */
export function TellTheOwner() {
  const { talk } = useI18n().texts
  const [step, setStep] = useState<'asking' | 'sending' | 'kept' | 'lost'>('asking')

  async function tell(reason: Reason) {
    if (step === 'sending') return
    setStep('sending')
    setStep((await raiseAlert(reason)) ? 'kept' : 'lost')
  }

  if (step === 'kept') return <Kept />
  return (
    <section className="slip" aria-labelledby="tell">
      <h2 id="tell">{talk.tell}</h2>
      <p>{talk.tellDetail}</p>
      {step === 'lost' && (
        <p role="alert" className="lost">
          {talk.lost}
        </p>
      )}
      <ul className="sentences">
        {REASONS.map((reason) => (
          <li key={reason}>
            <button
              type="button"
              aria-disabled={step === 'sending'}
              onClick={() => void tell(reason)}
            >
              {talk.reasons[reason]}
            </button>
          </li>
        ))}
      </ul>
      <p role="status">{step === 'sending' && talk.sending}</p>
    </section>
  )
}

/** The buttons are gone: the focus goes to what replaces them. */
function Kept() {
  const { talk } = useI18n().texts
  const answer = useRef<HTMLParagraphElement>(null)
  useLayoutEffect(() => answer.current?.focus(), [])
  return (
    <section className="slip">
      <p ref={answer} tabIndex={-1} className="kept">
        {talk.kept}
      </p>
      <p>{talk.next}</p>
    </section>
  )
}
