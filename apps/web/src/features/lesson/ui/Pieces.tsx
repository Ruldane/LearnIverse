import { Pizza } from '../../../design/bench/Pizza'
import { Strip } from '../../../design/bench/Strip'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Question, Side } from '../api/lesson'

interface Props {
  question: Pick<Question, 'scene' | Side>
  side: Side
  /** Cut into its parts, with one of them coloured. Before a difficulty, that would be the answer. */
  cut: boolean
}

export function Words({ question, side, cut }: Props) {
  const { lesson } = useI18n().texts
  const parts = String(question[side])
  return (
    <>
      <strong data-aloud>{lesson[question.scene][side].replace('{parts}', parts)}</strong>
      {cut && (
        <span className="cut-into" data-aloud>
          {lesson.cut.replace('{parts}', parts)}
        </span>
      )}
    </>
  )
}

export function Piece({ question, side, cut }: Props) {
  if (cut) return <Strip parts={question[side]} />
  return question.scene === 'pizzas' ? <Pizza /> : <Strip />
}
