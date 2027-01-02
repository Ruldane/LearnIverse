import { useI18n } from '../../../shared/i18n/I18n'
import { EXPLANATIONS, type Explanation, type Question } from '../api/lesson'
import { Slip } from '../../../design/bench/Slip'
import { withNumbers } from './words'

interface Props {
  question: Question
  follow: boolean
  explain: (explanation: Explanation) => void
  sayNothing: () => void
}

/** After a wrong answer: one click does not say what a child thinks, so they are asked. They may say nothing. */
export function Explaining({ question, follow, explain, sayNothing }: Props) {
  const texts = useI18n().texts.lesson.explaining
  return (
    <>
      <Slip follow={follow}>
        <p className="statement">{texts.question}</p>
        <p className="note">{texts.detail}</p>
      </Slip>
      <ul className="ways">
        {EXPLANATIONS.map((explanation) => (
          <li key={explanation}>
            <button type="button" onClick={() => explain(explanation)} data-aloud>
              {withNumbers(texts.ways[explanation], question)}
            </button>
          </li>
        ))}
        <li>
          <button type="button" className="quiet" onClick={sayNothing} data-aloud>
            {texts.nothing}
          </button>
        </li>
      </ul>
    </>
  )
}
