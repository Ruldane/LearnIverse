import { useRef } from 'react'

import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import { useFamily } from '../model/useFamily'

export function FamilySpace() {
  const { state, failed, open } = useFamily()
  const { family } = useI18n().texts
  const answer = useRef<HTMLDivElement>(null)

  // The button disappears once the space is open. Keyboard and screen reader continue on the answer.
  const openThenRead = async () => {
    if (await open()) answer.current?.focus()
  }
  return (
    <>
      <div ref={answer} tabIndex={-1}>
        <Answer key={state} tone={state === 'unknown' ? 'wrong' : 'pen'}>
          {family[state]}
        </Answer>
        {state === 'open' && <p className="note">{family.detail}</p>}
      </div>
      {failed && (
        <p className="problem" role="alert">
          {family.failed}
        </p>
      )}
      {state === 'none' && (
        <button type="button" onClick={() => void openThenRead()}>
          {family.openIt}
        </button>
      )}
    </>
  )
}
