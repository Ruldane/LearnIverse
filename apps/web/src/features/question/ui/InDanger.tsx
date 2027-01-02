import { useLayoutEffect, useRef } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { Numbers } from '../../talk/public'

/** It takes the place of the note, so that the words are no longer on the screen. */
export function InDanger({ told, hide }: { told: boolean; hide: () => void }) {
  const { question, talk } = useI18n().texts
  const first = useRef<HTMLParagraphElement>(null)
  useLayoutEffect(() => first.current?.focus(), [])
  return (
    <div className="in-danger">
      <p ref={first} tabIndex={-1} className="answer">
        {question.danger}
      </p>
      <p>{told ? question.told : question.notTold}</p>
      <Numbers />
      <p>{talk.adultDetail}</p>
      <button type="button" onClick={hide}>
        {question.hide}
      </button>
    </div>
  )
}
