import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Answers } from '../api/briefs'
import { useToday } from '../model/useToday'
import { Given } from './Given'
import { Proposal } from './Proposal'

/** For an adult: what the child gets today, and what decided it. The child never reads the reason. */
export function UsedToday(props: {
  workspaceId: string
  profileId: string
  writing: boolean
  decide: (pace: Answers['pace']) => void
}) {
  const { used, paces } = useI18n().texts.brief
  const today = useToday(props.workspaceId, props.profileId)
  const title = useId()
  const why = (reason: keyof typeof used.because) =>
    used.because[reason].replace('{pace}', today?.pace ? paces[today.pace] : '')
  return (
    <>
      <div className="before" role="group" aria-labelledby={title}>
        <h4 id={title}>{used.title}</h4>
        {today ? (
          <>
            <Given
              given={today}
              whyProblem={why(today.pace ? 'said' : 'usual')}
              whyLesson={why(today.because)}
            />
            {today.waiting && <p>{used.waiting}</p>}
            <p className="note">{used.detail}</p>
          </>
        ) : (
          <p className="note">{today === null ? used.unknown : used.checking}</p>
        )}
      </div>
      {today?.pace && today.proposal && (
        <Proposal
          written={today.pace}
          proposal={today.proposal}
          writing={props.writing}
          decide={props.decide}
        />
      )}
    </>
  )
}
