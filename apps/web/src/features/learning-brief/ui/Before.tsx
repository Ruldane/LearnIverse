import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Answers, Former } from '../api/briefs'
import { useNames } from './useNames'

/** What others replaced, the last one first. One gesture puts it back. */
export function Before(props: {
  list: readonly Former[]
  writing: boolean
  putBack: (answers: Answers) => void
}) {
  const { locale, texts } = useI18n()
  const { brief: words } = texts
  const names = useNames()
  const id = useId()
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' })
  if (!props.list.length) return null
  return (
    <div className="before">
      <h4 id={id}>{words.before}</h4>
      <ol aria-labelledby={id}>
        {props.list.map(({ replaced_on, ...answers }, place) => {
          const said = names(answers)
          const line = `${id}${place}`
          return (
            <li key={said}>
              <span>
                <span id={line}>{said}</span>
                <small>
                  {words.replacedOn.replace('{day}', day.format(new Date(replaced_on)))}
                </small>
              </span>
              <button
                type="button"
                id={`${line}back`}
                aria-labelledby={`${line}back ${line}`}
                aria-disabled={props.writing}
                onClick={() => props.putBack(answers)}
              >
                {words.putBack}
              </button>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
