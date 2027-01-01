import { useId, useRef, useState, type FormEvent } from 'react'

import { Slip } from '../../../design/bench/Slip'
import { Plates } from '../../../design/sheet/Plates'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Observed, Problem, Question } from '../api/problem'

interface Props {
  at: Problem & { question: Question }
  follow: boolean
  sending: boolean
  answer: (said: number | string) => void
}

/** A number as a child writes it: a unit after it is fine. Null when it is something else. */
function wholeNumber(written: string): number | null {
  const found = /^(\d{1,6})\s*g?$/i.exec(written.trim())
  return found ? Number(found[1]) : null
}

/** One question. What is not an answer stays on the page: it is no mistake. */
export function Asking({ at: { question, last }, follow, sending, answer }: Props) {
  const { activity } = useI18n().texts
  const [said, setSaid] = useState('')
  const [refused, setRefused] = useState(false)
  const field = useRef<HTMLInputElement>(null)
  const ids = { ask: useId(), refusal: useId() }
  const numbered = question.choices.length === 0

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const ready = numbered ? wholeNumber(said) : said || null
    setRefused(ready === null)
    if (ready !== null) answer(ready)
    else field.current?.focus()
  }
  const change = (next: string) => {
    if (!sending) setSaid(next)
  }
  return (
    <form className="to-find" onSubmit={submit}>
      <Slip follow={follow}>
        {last && <Follows last={last} question={question} />}
        <p className="statement">{question.statement}</p>
        {question.help && <p>{question.help}</p>}
        {question.drawing && (
          <Plates
            {...question.drawing}
            label={activity.plates
              .replace('{plates}', String(question.drawing.plates))
              .replace('{beside}', String(question.drawing.beside))}
          />
        )}
      </Slip>
      {numbered ? (
        <label>
          <span>{question.ask}</span>
          <input
            ref={field}
            inputMode="numeric"
            autoComplete="off"
            value={said}
            aria-invalid={refused}
            aria-describedby={refused ? ids.refusal : undefined}
            onChange={(event) => change(event.target.value)}
          />
        </label>
      ) : (
        <div role="radiogroup" aria-labelledby={ids.ask}>
          <span id={ids.ask}>{question.ask}</span>
          <Choices choices={question.choices} chosen={said} choose={change} />
        </div>
      )}
      {refused && (
        <p className="problem" role="alert" id={ids.refusal}>
          {numbered ? activity.numberFirst : activity.chooseFirst}
        </p>
      )}
      <div className="two-buttons">
        <button type="submit">{sending ? activity.sending : activity.confirm}</button>
        <button type="button" className="dashed" onClick={() => answer('unsure')}>
          {activity.unsure}
        </button>
      </div>
      <p className="note">{activity.detail}</p>
    </form>
  )
}

interface Chosen {
  choices: Question['choices']
  chosen: string
  choose: (id: string) => void
}

const Choices = ({ choices, chosen, choose }: Chosen) =>
  choices.map(({ id, text }) => (
    <label className="choice" key={id}>
      <input type="radio" name="problem" checked={chosen === id} onChange={() => choose(id)} />
      {text}
    </label>
  ))

/** What was observed in the answer before, then what comes now. */
function Follows({ last, question }: { last: Observed; question: Question }) {
  const { activity } = useI18n().texts
  const now = question.smaller ? activity.smaller : question.help ? activity.back : ''
  return <p>{[activity.result[last], now].filter(Boolean).join(' ')}</p>
}
