import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import { useToday } from '../model/useToday'

/** For an adult: what the child gets today, and what decided it. The child never reads the reason. */
export function UsedToday(props: { workspaceId: string; profileId: string }) {
  const { used, paces } = useI18n().texts.brief
  const today = useToday(props.workspaceId, props.profileId)
  const title = useId()
  const why = (reason: keyof typeof used.because) =>
    used.because[reason].replace('{pace}', today?.pace ? paces[today.pace] : '')
  return (
    <div className="before" role="group" aria-labelledby={title}>
      <h4 id={title}>{used.title}</h4>
      {today ? (
        <>
          <dl className="note facts">
            <dt>{used.problem}</dt>
            <dd>
              {used.problems[today.problem]} {why(today.pace ? 'said' : 'usual')}
            </dd>
            <dt>{used.lesson}</dt>
            <dd>
              {used.lessons[today.lesson]} {why(today.because)}
            </dd>
          </dl>
          {today.waiting && <p>{used.waiting}</p>}
          <p className="note">{used.detail}</p>
        </>
      ) : (
        <p className="note">{today === null ? used.unknown : used.checking}</p>
      )}
    </div>
  )
}
