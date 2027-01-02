import { useId, useLayoutEffect, useRef, useState, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { reportTrouble, TROUBLES, type Asked, type What } from '../api/trouble'

interface Props {
  at: Asked | null
  /** The way to somebody, when it is not about the page. */
  talk: ReactNode
}

/** In the same place at every moment of a lesson. Another question starts with a closed panel. */
export function Trouble({ at, talk }: Props) {
  const { trouble } = useI18n().texts
  if (!at) return <p>{trouble.show}</p>
  return <Panel key={`${at.session} ${at.turn}`} at={at} talk={talk} />
}

/** Four sentences, and nothing to write. Who can read it is said before the touch. */
function Panel({ at, talk }: { at: Asked; talk: ReactNode }) {
  const { trouble } = useI18n().texts
  const [open, setOpen] = useState(false)
  const [step, setStep] = useState<'asking' | 'sending' | 'kept' | 'lost'>('asking')
  const title = useId()

  async function say(what: What) {
    if (step === 'sending') return
    setStep('sending')
    setStep((await reportTrouble(at, what)) ? 'kept' : 'lost')
  }

  if (step === 'kept') return <Kept />
  return (
    <div className="trouble">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {trouble.title}
      </button>
      {open && (
        <div role="group" aria-labelledby={title} className="slip">
          <p id={title} className="statement">
            {trouble.ask}
          </p>
          <p>{trouble.reader}</p>
          {step === 'lost' && (
            <p role="alert" className="problem">
              {trouble.lost}
            </p>
          )}
          <ul>
            {TROUBLES.map((what) => (
              <li key={what}>
                <button
                  type="button"
                  aria-disabled={step === 'sending'}
                  onClick={() => void say(what)}
                >
                  {trouble.what[what]}
                </button>
              </li>
            ))}
          </ul>
          <p role="status">{step === 'sending' && trouble.sending}</p>
          <p>
            {trouble.notThePage} {talk}
          </p>
        </div>
      )}
    </div>
  )
}

/** The buttons are gone: the focus goes to what replaces them. */
function Kept() {
  const { trouble } = useI18n().texts
  const answer = useRef<HTMLParagraphElement>(null)
  useLayoutEffect(() => answer.current?.focus(), [])
  return (
    <p ref={answer} tabIndex={-1} className="trouble-kept">
      {trouble.kept}
    </p>
  )
}
