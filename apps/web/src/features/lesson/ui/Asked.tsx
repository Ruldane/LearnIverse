import { Slip } from '../../../design/bench/Slip'
import { useI18n } from '../../../shared/i18n/I18n'
import type { Lesson, Question } from '../api/lesson'
import { withNumbers } from './words'

interface Props {
  lesson: Lesson & { question: Question }
  follow: boolean
  /** Of the question, for the pieces that answer it. */
  id: string
}

/** Why the strips are cut, for the words that come with them. */
function reasonOf({ question, last, explanation }: Props['lesson']) {
  if (question.help_asked) return 'asked'
  if (explanation !== 'none' && explanation !== 'waiting') return explanation
  return last === 'not_observed' ? last : 'incorrect'
}

/** What is asked, in the same words in every place. */
export function Asked({ lesson, follow, id }: Props) {
  const texts = useI18n().texts.lesson
  const { question } = lesson
  const cut = question.help === 'strips'
  return (
    <Slip follow={follow}>
      {cut && <p>{withNumbers(texts.help[reasonOf(lesson)], question)}</p>}
      <p className="statement" id={id}>
        {question.statement}
      </p>
      {cut && question.scene === 'pizzas' && <p>{texts.asStrips}</p>}
    </Slip>
  )
}
