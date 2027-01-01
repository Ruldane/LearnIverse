import type { ReactNode } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { UsedToday } from '../api/today'

/** The problem and the lesson that a child gets, each with its reason when there is one. */
export function Given(props: {
  given: Pick<UsedToday, 'problem' | 'lesson'>
  whyProblem?: ReactNode
  whyLesson?: ReactNode
}) {
  const { used } = useI18n().texts.brief
  const { given, whyProblem, whyLesson } = props
  return (
    <dl className="note facts">
      <dt>{used.problem}</dt>
      <dd>
        {used.problems[given.problem]}
        {whyProblem && <> {whyProblem}</>}
      </dd>
      <dt>{used.lesson}</dt>
      <dd>
        {used.lessons[given.lesson]}
        {whyLesson && <> {whyLesson}</>}
      </dd>
    </dl>
  )
}
