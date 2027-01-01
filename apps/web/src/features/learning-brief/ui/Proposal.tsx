import { useId } from 'react'

import { useI18n } from '../../../shared/i18n/I18n'
import type { Answers } from '../api/briefs'
import type { Proposal as Proposed } from '../api/today'
import { Given } from './Given'

type Pace = Answers['pace']

/** The application never changes what an adult wrote: it shows facts, and they decide. */
export function Proposal(props: {
  written: Pace
  proposal: Proposed
  writing: boolean
  decide: (pace: Pace) => void
}) {
  const { locale, texts } = useI18n()
  const { proposal: words, paces } = texts.brief
  const { written, proposal, writing, decide } = props
  const title = useId()
  const day = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' })
  return (
    <div className="before" role="group" aria-labelledby={title}>
      <h4 id={title}>{words.title}</h4>
      <p>
        {words.because[proposal.because]
          .replace('{since}', day.format(new Date(proposal.since)))
          .replace('{pace}', paces[written])
          .replace('{days}', String(proposal.days))}
      </p>
      <p>{words.then.replace('{pace}', paces[proposal.pace])}</p>
      <Given given={proposal} />
      <div className="actions">
        <button type="button" aria-disabled={writing} onClick={() => decide(proposal.pace)}>
          {words.accept.replace('{pace}', paces[proposal.pace])}
        </button>
        <button type="button" aria-disabled={writing} onClick={() => decide(written)}>
          {words.keep.replace('{pace}', paces[written])}
        </button>
      </div>
      <p className="note">{words.detail}</p>
    </div>
  )
}
