import { Slip } from '../../../design/bench/Slip'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Lesson, Question } from '../api/lesson'
import { Step } from './Step'
import { withNumbers } from './words'

interface Props {
  lesson: Lesson & { question: Question }
  follow: boolean
  /** Of the question, for the pieces that answer it. */
  id: string
  /** One thing at a time: the help is read in the first step, and only the question stays in the second one. */
  step?: 1 | 2 | undefined
}

/** Why the strips are cut, for the words that come with them. */
function reasonOf({ question, last, explanation }: Props['lesson']) {
  if (question.help_asked) return 'asked'
  if (explanation !== 'none' && explanation !== 'waiting') return explanation
  return last === 'not_observed' ? last : 'incorrect'
}

/** What is asked, in the same words in every place. */
export function Asked({ lesson, follow, id, step }: Props) {
  const texts = useI18n().texts.lesson
  const { question } = lesson
  const cut = question.help === 'strips' && step !== 2
  return (
    <Slip follow={follow}>
      {step && <Step step={step} steps={2} />}
      {cut && <p>{withNumbers(texts.help[reasonOf(lesson)], question)}</p>}
      <p className="statement" id={id}>
        {question.statement}
      </p>
      {cut && question.scene === 'pizzas' && <p>{texts.asStrips}</p>}
    </Slip>
  )
}
