import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Decision } from '../api/drafts'
import { withChild } from './words'

interface Props {
  accepted: boolean
  child: string
  decide: (decision: Decision) => void
}

/** After the lesson, never before it: what each button changes is written above it. */
export function Deciding({ accepted, child, decide }: Props) {
  const { decide: texts } = useI18n().texts.lessons
  const title = useId()
  return (
    <section className="slip deciding" aria-labelledby={title}>
      <h2 id={title}>{withChild(accepted ? texts.change : texts.question, child)}</h2>
      <p>{withChild(accepted ? texts.changeDetail : texts.detail, child)}</p>
      <div className="actions">
        {!accepted && (
          <button type="button" className="first" onClick={() => decide('accepted')}>
            {texts.accept}
          </button>
        )}
        <button type="button" onClick={() => decide('refused')}>
          {accepted ? texts.takeBack : texts.refuse}
        </button>
      </div>
    </section>
  )
}
