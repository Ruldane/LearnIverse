import { useId, useState, type FormEvent } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Side } from '../api/lesson'
import { useSentence } from '../model/useSentence'
import { Asked } from './Asked'
import type { Props } from './Asking'
import { Otherwise } from './Otherwise'
import { Piece, Words } from './Pieces'
import { Trail } from './Trail'

/** In the workshop. The answer is a whole sentence, so that the child reads what they say before they say it. */
export function Concluding({ lesson, follow, tip, sending, answer, help, calm, more }: Props) {
  const { question, found } = lesson
  const { lesson: texts, workshop } = useI18n().texts
  const { gaps, said, started, move, turnAround } = useSentence()
  const [forgotten, setForgotten] = useState(false)
  const statement = useId()
  const cut = question.help === 'strips'
  const unlessSending = (change: () => void) => () => {
    if (!sending) change()
  }
  const conclude = (event: FormEvent) => {
    event.preventDefault()
    setForgotten(!said)
    if (said) answer(said)
  }
  return (
    <form onSubmit={conclude}>
      <div className="board">
        <Trail found={found} />
        <div className="finds">
          <Asked lesson={lesson} follow={follow} id={statement} step={calm ? 2 : undefined} />
          {cut && tip}
          <div className="exhibits" role="group" aria-labelledby={statement}>
            {(['first', 'second'] as const).map((side) => (
              <button
                type="button"
                className="exhibit"
                key={side}
                aria-pressed={gaps.includes(side)}
                onClick={unlessSending(() => move(side))}
              >
                <Words question={question} side={side} cut={cut} />
                {gaps.includes(side) && <em>{workshop.placed}</em>}
                <Piece question={question} side={side} cut={cut} />
              </button>
            ))}
          </div>
        </div>
      </div>
      <div className="claim">
        <Sentence lesson={lesson} gaps={gaps} />
        {forgotten && !said && (
          <p className="problem" role="alert">
            {workshop.missing}
          </p>
        )}
        {started && (
          <button type="button" className="turn" onClick={unlessSending(turnAround)}>
            {workshop.turn}
          </button>
        )}
        <button type="submit">{sending ? texts.sending : workshop.conclude}</button>
      </div>
      <Otherwise cut={cut} unsure={() => answer('unsure')} help={help} calm={calm} more={more} />
    </form>
  )
}

/** Said again to a screen reader at each change. */
function Sentence({
  lesson: { question },
  gaps,
}: Pick<Props, 'lesson'> & { gaps: readonly (Side | undefined)[] }) {
  const { lesson: texts, workshop } = useI18n().texts
  const { before, between, after } = workshop[question.scene]
  const [first, second] = gaps.map((side) => (
    <span className={side ? 'gap full' : 'gap'}>
      {side ? texts[question.scene][side].replace('{parts}', String(question[side])) : workshop.gap}
    </span>
  ))
  return (
    <p className="sentence" role="status">
      {before} {first} {between}{' '}
      <span className="to-the-end">
        {second}
        {after}
      </span>
    </p>
  )
}
