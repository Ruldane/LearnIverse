import { useRef } from 'react'

import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Family } from '../model/useFamily'

export function FamilySpace({ family: { state, failed, open } }: { family: Family }) {
  const { family } = useI18n().texts
  const answer = useRef<HTMLDivElement>(null)
  const step = state.step === 'learner' ? 'open' : state.step

  // The button disappears once the space is open. Keyboard and screen reader continue on the answer.
  const openThenRead = async () => {
    if (await open()) answer.current?.focus()
  }
  return (
    <>
      <div ref={answer} tabIndex={-1}>
        <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
          {family[step]}
        </Answer>
        {step === 'open' && (
          <p className="note">{state.step === 'learner' ? family.learnerDetail : family.detail}</p>
        )}
      </div>
      {failed && (
        <p className="problem" role="alert">
          {family.failed}
        </p>
      )}
      {step === 'none' && (
        <button type="button" onClick={() => void openThenRead()}>
          {family.openIt}
        </button>
      )}
    </>
  )
}
