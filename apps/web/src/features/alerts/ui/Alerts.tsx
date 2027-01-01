import { useLayoutEffect, useRef, useState } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Alert } from '../api/alerts'
import { useAlerts } from '../model/useAlerts'
import { AlertSlip } from './AlertSlip'
import { ForTheOwner } from './ForTheOwner'

/** The alerts of children: those to read, then those that were. */
export function Alerts() {
  const { alerts: words } = useI18n().texts
  const { state, mark } = useAlerts()
  if (state.step === 'notOwner') return <ForTheOwner account={state.account} />
  if (state.step !== 'open')
    return (
      <p className="slip" role="status">
        {words[state.step]}
      </p>
    )
  const waiting = state.alerts.filter((alert) => !alert.readAt)
  const read = state.alerts.filter((alert) => alert.readAt)
  return (
    <>
      <Waiting alerts={waiting} mark={mark} />
      {read.length > 0 && (
        <section aria-labelledby="read">
          <h2 id="read">{words.before}</h2>
          <ul>
            {read.map((alert) => (
              <AlertSlip key={alert.id} alert={alert} />
            ))}
          </ul>
        </section>
      )}
    </>
  )
}

function Waiting({ alerts, mark }: { alerts: Alert[]; mark: (id: string) => Promise<boolean> }) {
  const { alerts: words } = useI18n().texts
  const [step, setStep] = useState<'reading' | 'saving' | 'saved' | 'lost'>('reading')
  const title = useRef<HTMLHeadingElement>(null)
  // The button that was touched is gone.
  useLayoutEffect(() => {
    if (step === 'saved') title.current?.focus()
  }, [step])

  async function save(id: string) {
    if (step === 'saving') return
    setStep('saving')
    setStep((await mark(id)) ? 'saved' : 'lost')
  }

  return (
    <section aria-labelledby="waiting">
      <h2 id="waiting" ref={title} tabIndex={-1}>
        {words.toRead.replace('{count}', String(alerts.length))}
      </h2>
      {step === 'lost' && (
        <p role="alert" className="lost">
          {words.lost}
        </p>
      )}
      {alerts.length === 0 ? <p className="slip">{words.none}</p> : <p>{words.advice}</p>}
      <ul>
        {alerts.map((alert) => (
          <AlertSlip
            key={alert.id}
            alert={alert}
            saving={step === 'saving'}
            save={() => void save(alert.id)}
          />
        ))}
      </ul>
    </section>
  )
}
