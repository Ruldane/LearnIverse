import { Fragment, useId, useState } from 'react'

import { Answer } from '../../../design/sheet/Answer'
import { Line } from '../../../design/sheet/Line'
import { useI18n } from '../../../shared/i18n/I18n'
import type { GivenAnswer, LessonRecord, PractisedSkill } from '../api/records'
import { useRecords } from '../model/useRecords'
import { LookedWrong } from './LookedWrong'
import { ProblemRecords } from './ProblemRecords'
import { withNumbers } from './words'

interface Child {
  id: string
  alias: string
}

/** For an adult: facts about the last lessons of one child at a time, never a level. */
export function LessonRecords(props: { workspaceId: string; learners: readonly Child[] }) {
  const { records: texts } = useI18n().texts
  const { workspaceId, learners } = props
  const [chosen, setChosen] = useState<string>()
  const title = useId()
  const child = learners.find(({ id }) => id === chosen) ?? learners[0]
  if (!child) return null
  return (
    <section className="brief" aria-labelledby={title}>
      <h3 id={title}>{texts.title}</h3>
      <Line
        label={texts.child}
        value={child.id}
        choices={learners.map(({ id, alias }) => [id, alias])}
        choose={setChosen}
      />
      {/* Another child starts from nothing: no lesson passes from one to the other. */}
      <Fragment key={child.id}>
        <h4>{texts.problem.lesson}</h4>
        <OfOneChild workspaceId={workspaceId} profileId={child.id} />
        <p className="note">{texts.detail}</p>
        <h4>{texts.problem.title}</h4>
        <ProblemRecords workspaceId={workspaceId} profileId={child.id} />
      </Fragment>
    </section>
  )
}

function OfOneChild({ workspaceId, profileId }: { workspaceId: string; profileId: string }) {
  const { records: texts } = useI18n().texts
  const records = useRecords(workspaceId, profileId)
  if (!records?.lessons.length) {
    const step = records ? 'none' : records === null ? 'unknown' : 'checking'
    return (
      <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
        {texts[step]}
      </Answer>
    )
  }
  return (
    <>
      {records.skills.map((skill) => (
        <Remembered key={skill.skill} skill={skill} />
      ))}
      {records.lessons.map((record) => (
        <OneLesson key={record.started_at} record={record} />
      ))}
    </>
  )
}

/** Days and answers, never a level, and never a comparison with another child. */
function Remembered({ skill }: { skill: PractisedSkill }) {
  const { locale, texts } = useI18n()
  const { memory } = texts.records
  // The day has no hour: without this, it is the day before in America.
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' })
  return (
    <>
      <p className="note">{memory.skills[skill.skill]}</p>
      <p className="remembered">
        {memory.states[skill.state]
          .replace('{days}', String(skill.days))
          .replace('{day}', day.format(new Date(skill.again_on)))}
      </p>
      <p className="note">{memory.waits}</p>
    </>
  )
}

/** Closed at first: a brother or a sister may stand next to the adult. */
function OneLesson({ record }: { record: LessonRecord }) {
  const { locale, texts } = useI18n()
  const { state, answers, started_at, troubles = [] } = record
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeStyle: 'short' })
  return (
    <details className="record">
      <summary>
        <strong>{day.format(new Date(started_at))}</strong> {texts.records.states[state]}{' '}
        {texts.records.count.replace('{count}', String(answers.length))}{' '}
        {troubles.length > 0 &&
          texts.trouble.read.count.replace('{count}', String(troubles.length))}
      </summary>
      <ol>
        {answers.map((given, place) => (
          <li key={place}>
            <Fact given={given} />
          </li>
        ))}
      </ol>
      {troubles.length > 0 && <LookedWrong troubles={troubles} />}
    </details>
  )
}

function Fact({ given }: { given: GivenAnswer }) {
  const { records: texts, lesson } = useI18n().texts
  const { first, second, answer, observation, explanation } = given
  const pieces = (given.helped ? texts.helped : texts.pieces)
    .replace('{first}', String(first))
    .replace('{second}', String(second))
  const bigger = observation === 'independent_correct' || observation === 'assisted_correct'
  const said = answer === 'unsure' ? texts.unsure : bigger ? texts.bigger : texts.notBigger
  const words = [
    said
      .replace('{pieces}', pieces)
      .replace('{chosen}', String(answer === 'second' ? second : first)),
    explanation &&
      texts.said.replace('{words}', withNumbers(lesson.explaining.ways[explanation], given)),
    given.by_assistant && texts.assistant,
  ]
  return words.filter(Boolean).join(' ')
}
