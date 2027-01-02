import { useId, useState, type FormEvent, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Choice, Lesson, Question } from '../api/lesson'
import { Asked } from './Asked'
import { Besides } from './Besides'
import { HelpFirst } from './HelpFirst'
import { Piece, Words } from './Pieces'

export interface Props {
  lesson: Lesson & { question: Question }
  follow: boolean
  tip: ReactNode
  sending: boolean
  answer: (choice: Choice) => void
  help: () => void
  /** One thing at a time. */
  calm: boolean
  /** What is behind "Something else" then, with the help. */
  more: ReactNode
}

/** On the mat. Touching a piece only chooses it: a touch by accident is not an answer. */
export function Asking({ lesson, follow, tip, sending, answer, help, calm, more }: Props) {
  const { question, turn } = lesson
  const texts = useI18n().texts.lesson
  const [chosen, setChosen] = useState<Choice>()
  const [forgotten, setForgotten] = useState(false)
  const statement = useId()
  const cut = question.help === 'strips'

  const submit = (event: FormEvent) => {
    event.preventDefault()
    setForgotten(!chosen)
    if (chosen) answer(chosen)
  }
  const radio = (choice: Choice) => (
    <input
      type="radio"
      name="answer"
      checked={chosen === choice}
      onChange={() => {
        if (!sending) setChosen(choice)
      }}
    />
  )
  return (
    <form onSubmit={submit}>
      <Asked lesson={lesson} follow={follow} id={statement} step={calm ? 2 : undefined} />
      {cut && tip}
      <div
        className={cut ? 'pieces strips' : `pieces ${question.scene}`}
        role="radiogroup"
        aria-labelledby={statement}
      >
        {(['first', 'second'] as const).map((side) => (
          <label className="choice" key={side}>
            {radio(side)}
            <Words question={question} side={side} cut={cut} />
            <Piece question={question} side={side} cut={cut} />
          </label>
        ))}
        <label className="choice unsure">
          {radio('unsure')}
          <strong data-aloud>{texts.unsure}</strong>
        </label>
      </div>
      {forgotten && !chosen && (
        <p className="problem" role="alert">
          {texts.chooseFirst}
        </p>
      )}
      <button type="submit">{sending ? texts.sending : texts.confirm}</button>
      <Besides calm={calm}>
        {!cut && <HelpFirst help={help} />}
        {more}
      </Besides>
      {!calm && <p>{texts.turn.replace('{turn}', String(turn))}</p>}
    </form>
  )
}
