import { useId, type ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Lesson, Question } from '../api/lesson'
import { Asked } from './Asked'

interface Props {
  lesson: Lesson & { question: Question }
  follow: boolean
  tip: ReactNode
  goOn: () => void
}

/** One thing at a time: the question, and the help that came for it. Nothing is asked before "Go on". */
export function Reading({ lesson, follow, tip, goOn }: Props) {
  const { view, places } = useI18n().texts
  return (
    <>
      <Asked lesson={lesson} follow={follow} id={useId()} step={1} />
      {lesson.question.help === 'strips' && tip}
      <button type="button" onClick={goOn}>
        {view.goOn}
      </button>
      <p>{places.kept}</p>
    </>
  )
}
