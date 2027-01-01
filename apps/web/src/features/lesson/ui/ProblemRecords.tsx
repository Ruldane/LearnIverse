import { Answer } from '../../../design/sheet/Answer'
import { useI18n } from '../../../shared/i18n/I18n'
import type { ProblemRecord, ProblemReply } from '../api/problem-records'
import { useProblemRecords } from '../model/useProblemRecords'

/** For an adult: what one child answered to their problem, as facts. */
export function ProblemRecords(props: { workspaceId: string; profileId: string }) {
  const { locale, texts } = useI18n()
  const { problem: words } = texts.records
  const records = useProblemRecords(props.workspaceId, props.profileId, locale)
  if (!records?.length) {
    const step = records ? 'none' : records === null ? 'unknown' : 'checking'
    return (
      <Answer key={step} tone={step === 'unknown' ? 'wrong' : 'pen'}>
        {words[step]}
      </Answer>
    )
  }
  return (
    <>
      {records.map((record) => (
        <OneRun key={record.started_at} record={record} />
      ))}
      <p className="note">{words.detail}</p>
    </>
  )
}

/** Closed at first: a brother or a sister may stand next to the adult. */
function OneRun({ record: { started_at, state, answers } }: { record: ProblemRecord }) {
  const { locale, texts } = useI18n()
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeStyle: 'short' })
  return (
    <details className="record">
      <summary>
        <strong>{day.format(new Date(started_at))}</strong> {texts.records.problem.states[state]}{' '}
        {texts.records.count.replace('{count}', String(answers.length))}
      </summary>
      <ol>
        {answers.map((reply, place) => (
          <li key={place}>
            {/* A story is written once, above the first question about it. */}
            {reply.statement !== answers[place - 1]?.statement && (
              <p className="note">{reply.statement}</p>
            )}
            <Fact reply={reply} />
          </li>
        ))}
      </ol>
    </details>
  )
}

function Fact({ reply }: { reply: ProblemReply }) {
  const { problem: words, assistant } = useI18n().texts.records
  const { ask, said, helped, observation } = reply
  const right = observation === 'independent_correct' || observation === 'assisted_correct'
  const fact =
    said === null
      ? [helped ? words.unsureWithHelp : words.unsure]
      : [
          (helped ? words.answeredWithHelp : words.answered).replace('{said}', said),
          right ? words.right : words.notRight,
        ]
  return [ask, ...fact, reply.by_assistant && assistant].filter(Boolean).join(' ')
}
