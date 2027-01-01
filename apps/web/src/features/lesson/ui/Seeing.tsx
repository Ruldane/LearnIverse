import { useI18n } from '../../../shared/i18n/I18n'
import type { Observed, Question } from '../api/lesson'
import { Piece, Words } from './Pieces'
import { Slip } from '../../../design/bench/Slip'

interface Props {
  question: Question
  last: Observed
  goOn: () => void
}

/** Between two questions: the pieces of the one that was answered, for as long as the child wants. */
export function Seeing({ question, last, goOn }: Props) {
  const texts = useI18n().texts.lesson
  return (
    <>
      <Slip follow>
        <p className="statement">{texts.result[last]}</p>
        {question.scene === 'pizzas' && <p>{texts.asStrips}</p>}
        <p className="note">{texts.look}</p>
      </Slip>
      <div className="pieces strips">
        {(['first', 'second'] as const).map((side) => (
          <div className="seen" key={side}>
            <Words question={question} side={side} cut />
            <Piece question={question} side={side} cut />
          </div>
        ))}
      </div>
      <button type="button" onClick={goOn}>
        {texts.next}
      </button>
    </>
  )
}
